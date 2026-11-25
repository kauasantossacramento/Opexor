"""Modelos de conteúdo do site da Opexor.

Tudo que aparece no site pode ser editado pelo painel (/painel/): textos das seções,
linhas de fornecimento, catálogo de produtos, compras públicas (sessões e atas),
demandas para fornecedores, conteúdos, perguntas frequentes, avisos e documentos.
Formulários enviados pelo site (cotações, pedidos de adesão, cadastros de fornecedores,
contato e canal de ética) também ficam salvos aqui.
"""
import secrets
from datetime import timedelta

from django.core.validators import FileExtensionValidator, MinValueValidator
from django.db import models
from django.urls import reverse
from django.utils import timezone
from django.utils.text import slugify

from .validators import formatar_cnpj, validar_cnpj

DOC_VALIDATOR = FileExtensionValidator(["pdf", "doc", "docx", "odt", "jpg", "jpeg", "png"])
LOGO_VALIDATOR = FileExtensionValidator(["svg", "png", "jpg", "jpeg", "webp"])
CATALOGO_VALIDATOR = FileExtensionValidator(["pdf", "xls", "xlsx", "ods", "csv", "doc", "docx", "zip"])
UFS = [(uf, uf) for uf in (
    "AC AL AM AP BA CE DF ES GO MA MG MS MT PA PB PE PI PR RJ RN RO RR RS SC SE SP TO".split())]


def slug_unico(obj, base, campo="slug", limite=150):
    base = slugify(base)[:limite] or obj.__class__.__name__.lower()
    slug, n = base, 2
    while obj.__class__.objects.filter(**{campo: slug}).exclude(pk=obj.pk).exists():
        slug, n = f"{base}-{n}", n + 1
    return slug


def linhas_de(texto):
    return [i.strip(" -•;") for i in (texto or "").splitlines() if i.strip()]


def pares_de(texto):
    """Linhas no formato 'Título | texto' → [(título, texto)]."""
    out = []
    for linha in linhas_de(texto):
        t, _, d = linha.partition("|")
        out.append((t.strip(), d.strip()))
    return out


class Ordenavel(models.Model):
    ordem = models.PositiveIntegerField("ordem", default=0, help_text="Menor aparece primeiro.")
    ativo = models.BooleanField("ativo/visível", default=True)

    class Meta:
        abstract = True
        ordering = ["ordem", "id"]


# --------------------------------------------------------------------------- Configuração
class ConfiguracaoSite(models.Model):
    """Registro único com dados gerais da empresa."""

    nome = models.CharField("nome da marca", max_length=120, default="Opexor")
    razao_social = models.CharField("razão social", max_length=200, default="Opexor Comércio Atacadista LTDA")
    cnpj = models.CharField("CNPJ", max_length=20, blank=True, default="63.140.219/0001-06")
    inscricao_estadual = models.CharField("inscrição estadual", max_length=30, blank=True)
    slogan = models.CharField(
        "slogan", max_length=200,
        default="Compras, contratos, fornecedores e operações em um único fluxo.")
    logo = models.FileField("logo (fundo claro)", upload_to="site/", blank=True, validators=[LOGO_VALIDATOR],
                            help_text="SVG ou PNG. Deixe vazio para usar a logo oficial do manual.")
    logo_branca = models.FileField("logo (fundo escuro)", upload_to="site/", blank=True,
                                   validators=[LOGO_VALIDATOR])
    telefone = models.CharField("telefone", max_length=40, blank=True)
    whatsapp = models.CharField("WhatsApp (só números, com DDI)", max_length=20, blank=True,
                                help_text="Ex.: 5577999999999. Exibe o botão flutuante do WhatsApp.")
    email = models.EmailField("e-mail", blank=True)
    email_compras_publicas = models.EmailField("e-mail para órgãos públicos", blank=True,
                                               help_text="Opcional. Exibido na página de compras públicas.")
    email_recebimento = models.EmailField(
        "e-mail que recebe formulários", blank=True,
        help_text="Opcional. Exige SMTP configurado no servidor.")
    endereco = models.TextField(
        "endereço",
        default="Av. Olívia Flores, 286, Sala 505, Candeias, Vitória da Conquista – BA, 45028-100")
    cidade = models.CharField("cidade", max_length=80, default="Vitória da Conquista")
    cep = models.CharField("CEP", max_length=10, blank=True, default="45028-100")
    uf = models.CharField("UF", max_length=2, choices=UFS, default="BA")
    mapa_embed = models.URLField("link de incorporação do Google Maps", blank=True, max_length=800,
                                 help_text="Google Maps → Compartilhar → Incorporar mapa → copie só o link do src.")
    horario = models.CharField("horário de atendimento", max_length=120, default="Segunda a sexta, 8h às 18h")
    area_atuacao = models.CharField("área de atuação (texto curto)", max_length=160, default="Bahia e Nordeste",
                                    help_text="Usado nos dados para o Google (areaServed).")
    instagram = models.URLField(blank=True)
    linkedin = models.URLField(blank=True)
    facebook = models.URLField(blank=True)
    youtube = models.URLField(blank=True)
    meta_descricao = models.CharField(
        "descrição para o Google", max_length=300,
        default="Opexor: fornecimento atacadista para empresas e órgãos públicos — material de escritório, "
                "informática, móveis, máquinas e equipamentos — com cotação online e gestão de compras.",
    )
    google_verificacao = models.CharField("código de verificação do Google Search Console",
                                          max_length=120, blank=True)
    aviso_cookies = models.BooleanField("exibir aviso de privacidade/cookies", default=True)
    catalogo_ativo = models.BooleanField(
        "exibir catálogo de produtos", default=True,
        help_text="Desligado: some o menu Catálogo e os botões “Adicionar à cotação”.")
    PUBLICO_HOME = [
        ("auto", "Exibir só quando houver sessões próximas ou atas abertas a adesão"),
        ("sempre", "Sempre exibir"),
        ("nunca", "Nunca exibir"),
    ]
    publico_home = models.CharField(
        "seção de compras públicas na página inicial", max_length=10, choices=PUBLICO_HOME, default="auto",
        help_text="Controla o bloco de licitações e atas da página inicial.")
    publico_menu_auto = models.BooleanField(
        "ocultar “Compras públicas” do menu quando não houver sessões nem atas", default=False)
    dias_alerta_certidao = models.PositiveIntegerField(
        "avisar certidões que vencem em (dias)", default=15,
        help_text="O painel destaca documentos de habilitação que vencem dentro deste prazo.")
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "configuração do site"
        verbose_name_plural = "⚙️ Configurações do site"

    def __str__(self):
        return "Configurações gerais"

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def carregar(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    @property
    def telefone_link(self):
        return "".join(c for c in self.telefone if c.isdigit() or c == "+")

    @property
    def redes(self):
        return [(n, u) for n, u in (("instagram", self.instagram), ("linkedin", self.linkedin),
                                    ("facebook", self.facebook), ("youtube", self.youtube)) if u]


# --------------------------------------------------------------------------- Seções de texto
class Secao(models.Model):
    """Bloco de texto editável. Cada seção do site tem uma chave fixa."""

    PAGINAS = [
        ("home", "Página inicial"),
        ("sobre", "A Opexor"),
        ("solucoes", "Linhas de fornecimento"),
        ("catalogo", "Catálogo"),
        ("cotacao", "Cotação"),
        ("publico", "Compras públicas"),
        ("fornecedores", "Fornecedores"),
        ("conteudos", "Conteúdos"),
        ("contato", "Contato"),
        ("etica", "Canal de ética"),
        ("privacidade", "Privacidade"),
    ]
    chave = models.SlugField("identificador", max_length=60, unique=True,
                             help_text="Usado pelo site para localizar o bloco. Não altere.")
    pagina = models.CharField("página", max_length=30, choices=PAGINAS, default="home")
    nome = models.CharField("nome interno", max_length=120)
    sobretitulo = models.CharField("rótulo (texto pequeno)", max_length=120, blank=True)
    titulo = models.CharField("título", max_length=200, blank=True)
    destaque = models.CharField("trecho em destaque no título", max_length=80, blank=True,
                                help_text="Trecho do título que aparece em negrito/azul elétrico.")
    subtitulo = models.CharField("subtítulo", max_length=300, blank=True)
    texto = models.TextField("texto", blank=True, help_text="Deixe uma linha em branco para separar parágrafos.")
    itens = models.TextField("lista de itens", blank=True,
                             help_text="Um item por linha. Para título + texto use: Título | texto")
    imagem = models.ImageField("imagem", upload_to="secoes/", blank=True)
    botao_texto = models.CharField("texto do botão", max_length=60, blank=True)
    botao_link = models.CharField("link do botão", max_length=300, blank=True)
    ativo = models.BooleanField("exibir seção", default=True)

    class Meta:
        verbose_name = "seção de texto"
        verbose_name_plural = "📝 Textos das seções"
        ordering = ["pagina", "id"]

    def __str__(self):
        return f"{self.get_pagina_display()} › {self.nome}"

    @property
    def lista(self):
        return linhas_de(self.itens)

    @property
    def pares(self):
        return pares_de(self.itens)


# --------------------------------------------------------------------------- Avisos
class Aviso(Ordenavel):
    """Aviso que pode aparecer dentro de uma seção, numa faixa no topo ou em uma janela (modal)."""

    TIPOS = [
        ("licitacao", "🏛️ Compras públicas"),
        ("produto", "📦 Produto / catálogo"),
        ("demanda", "🔎 Demanda para fornecedores"),
        ("informativo", "ℹ️ Informativo"),
        ("urgente", "⚠️ Urgente"),
        ("novidade", "✨ Novidade"),
    ]
    FORMATOS = [
        ("secao", "Cartão dentro da seção escolhida"),
        ("modal", "Janela (modal) ao abrir a página"),
        ("faixa", "Faixa fina no topo do site"),
    ]
    LOCAIS = [
        ("todas", "Todas as páginas"),
        ("home", "Início — logo abaixo do banner"),
        ("home-linhas", "Início — seção Linhas de fornecimento"),
        ("home-publico", "Início — seção Compras públicas"),
        ("sobre", "A Opexor"),
        ("solucoes", "Linhas de fornecimento"),
        ("catalogo", "Catálogo"),
        ("cotacao", "Cotação"),
        ("publico", "Compras públicas"),
        ("fornecedores", "Fornecedores"),
        ("contato", "Contato"),
        ("conteudos", "Conteúdos"),
    ]
    FREQUENCIAS = [
        ("sessao", "Uma vez por visita"),
        ("sempre", "Sempre que abrir a página"),
        ("uma-vez", "Só uma vez por visitante"),
    ]

    tipo = models.CharField("tipo", max_length=20, choices=TIPOS, default="novidade")
    formato = models.CharField("como exibir", max_length=10, choices=FORMATOS, default="secao")
    local = models.CharField("onde exibir", max_length=20, choices=LOCAIS, default="home")
    titulo = models.CharField("título", max_length=160)
    texto = models.TextField("texto", blank=True)
    imagem = models.ImageField("imagem", upload_to="avisos/", blank=True)
    botao_texto = models.CharField("texto do botão", max_length=60, blank=True)
    botao_link = models.CharField("link do botão", max_length=300, blank=True)
    licitacao = models.ForeignKey("Licitacao", verbose_name="licitação / ata relacionada", null=True, blank=True,
                                  on_delete=models.SET_NULL, related_name="avisos",
                                  help_text="Se escolher, o botão leva para a página da licitação.")
    produto = models.ForeignKey("Produto", verbose_name="produto relacionado", null=True, blank=True,
                                on_delete=models.SET_NULL, related_name="avisos")
    demanda = models.ForeignKey("Demanda", verbose_name="demanda relacionada", null=True, blank=True,
                                on_delete=models.SET_NULL, related_name="avisos")
    anexo = models.FileField("anexo (PDF)", upload_to="avisos/", blank=True, validators=[DOC_VALIDATOR])
    inicio = models.DateTimeField("mostrar a partir de", default=timezone.now)
    fim = models.DateTimeField("mostrar até", null=True, blank=True, help_text="Vazio = sem data para sair do ar.")
    frequencia = models.CharField("frequência do modal", max_length=10, choices=FREQUENCIAS, default="sessao")
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta(Ordenavel.Meta):
        verbose_name = "aviso"
        verbose_name_plural = "📢 Avisos (seção, faixa e modal)"

    def __str__(self):
        return self.titulo

    @property
    def link(self):
        if self.botao_link:
            return self.botao_link
        for rel in (self.licitacao, self.produto, self.demanda):
            if rel is not None:
                return rel.get_absolute_url()
        if self.anexo:
            return self.anexo.url
        return ""

    @property
    def tipo_nome(self):
        return self.get_tipo_display().split(" ", 1)[-1]

    @property
    def chave_cliente(self):
        return f"aviso-{self.pk}-{int(self.atualizado_em.timestamp())}"

    @classmethod
    def vigentes(cls):
        agora = timezone.now()
        return (cls.objects.filter(ativo=True, inicio__lte=agora)
                .filter(models.Q(fim__isnull=True) | models.Q(fim__gte=agora))
                .select_related("licitacao", "produto", "demanda"))


# --------------------------------------------------------------------------- Linhas de fornecimento
class Linha(Ordenavel):
    """Linha de fornecimento (grupo de produtos) ou serviço. Cada uma tem página própria."""

    TIPOS = [("produto", "Linha de produtos"), ("servico", "Serviço")]
    ICONES = [
        ("papel", "Escritório / papelaria"),
        ("computador", "Informática / computador"),
        ("toner", "Suprimentos / cartucho"),
        ("cadeira", "Móveis / cadeira"),
        ("maquina", "Máquinas e equipamentos"),
        ("caixa", "Caixa / mercadorias em geral"),
        ("livro", "Livros e publicações"),
        ("grafico", "Consultoria / gráfico"),
        ("aperto", "Representação / parceria"),
        ("fluxo", "Fluxo / operações"),
    ]
    titulo = models.CharField("título", max_length=120)
    slug = models.SlugField(max_length=140, unique=True, blank=True)
    tipo = models.CharField("tipo", max_length=10, choices=TIPOS, default="produto")
    resumo = models.CharField("resumo", max_length=220)
    descricao = models.TextField("descrição (página da linha)", blank=True,
                                 help_text="Linha em branco separa parágrafos.")
    entregas = models.TextField("o que fornecemos", blank=True, help_text="Um item por linha.")
    publico = models.TextField("indicado para", blank=True, help_text="Um item por linha.")
    icone = models.CharField("ícone", max_length=20, choices=ICONES, default="caixa")
    cnae = models.CharField("CNAE relacionado", max_length=20, blank=True,
                            help_text="Opcional. Ex.: 46.47-8-01. Exibido como atividade registrada.")
    imagem = models.ImageField("imagem (opcional)", upload_to="linhas/", blank=True)
    meta_descricao = models.CharField("descrição para o Google", max_length=300, blank=True)

    class Meta(Ordenavel.Meta):
        verbose_name = "linha de fornecimento"
        verbose_name_plural = "🧭 Linhas de fornecimento"

    def __str__(self):
        return self.titulo

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slug_unico(self, self.titulo)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("core:linha", args=[self.slug])

    @property
    def lista_entregas(self):
        return linhas_de(self.entregas)

    @property
    def lista_publico(self):
        return linhas_de(self.publico)


class Produto(Ordenavel):
    """Item do catálogo. Sem preço: o cliente adiciona à lista e pede cotação."""

    UNIDADES = [
        ("un", "unidade"), ("cx", "caixa"), ("pct", "pacote"), ("resma", "resma"), ("kit", "kit"),
        ("par", "par"), ("rolo", "rolo"), ("galao", "galão"), ("m", "metro"), ("kg", "quilo"), ("lote", "lote"),
    ]
    linha = models.ForeignKey(Linha, verbose_name="linha", on_delete=models.PROTECT, related_name="produtos")
    nome = models.CharField("nome", max_length=160)
    slug = models.SlugField(max_length=180, unique=True, blank=True)
    codigo = models.CharField("código interno / SKU", max_length=40, blank=True)
    marca = models.CharField("marca / fabricante", max_length=80, blank=True)
    unidade = models.CharField("unidade de venda", max_length=10, choices=UNIDADES, default="un")
    resumo = models.CharField("resumo", max_length=200)
    descricao = models.TextField("descrição", blank=True, help_text="Linha em branco separa parágrafos.")
    especificacoes = models.TextField("especificações técnicas", blank=True,
                                      help_text="Uma por linha no formato: Característica | valor")
    palavras_chave = models.CharField("palavras-chave de busca", max_length=200, blank=True,
                                      help_text="Sinônimos que o cliente pode digitar. Ex.: sulfite, A4, chamex")
    imagem = models.ImageField("foto", upload_to="produtos/", blank=True)
    destaque = models.BooleanField("destacar na página inicial", default=False)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta(Ordenavel.Meta):
        verbose_name = "produto"
        verbose_name_plural = "📦 Catálogo de produtos"
        ordering = ["linha__ordem", "ordem", "nome"]

    def __str__(self):
        return self.nome

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slug_unico(self, self.nome)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("core:produto", args=[self.slug])

    @property
    def lista_especificacoes(self):
        return pares_de(self.especificacoes)

    @classmethod
    def visiveis(cls):
        return cls.objects.filter(ativo=True, linha__ativo=True).select_related("linha")


# --------------------------------------------------------------------------- Cotações
def gerar_protocolo_cotacao():
    return "COT-" + timezone.now().strftime("%y%m") + "-" + secrets.token_hex(2).upper()


class Cotacao(models.Model):
    """Pedido de cotação enviado pelo site (com itens do catálogo e/ou itens livres)."""

    TIPOS = [
        ("empresa", "Empresa privada"),
        ("prefeitura", "Prefeitura / secretaria municipal"),
        ("orgao", "Órgão estadual ou federal"),
        ("educacao", "Escola / universidade"),
        ("saude", "Hospital / clínica"),
        ("terceiro-setor", "Associação / terceiro setor"),
        ("revenda", "Revenda"),
        ("outro", "Outro"),
    ]
    MODALIDADES = [
        ("direta", "Compra direta / pedido"),
        ("contrato", "Fornecimento contínuo (contrato)"),
        ("pesquisa", "Pesquisa de preços para licitação"),
        ("adesao", "Dispensa ou adesão a ata"),
    ]
    PRAZOS = [
        ("urgente", "Urgente (até 7 dias)"),
        ("15", "Em até 15 dias"),
        ("30", "Em até 30 dias"),
        ("planejamento", "Em planejamento"),
    ]
    STATUS = [
        ("nova", "Recebida"),
        ("analise", "Em análise"),
        ("enviada", "Cotação enviada"),
        ("aprovada", "Pedido aprovado"),
        ("entregue", "Entregue"),
        ("perdida", "Não aprovada"),
        ("arquivada", "Arquivada"),
    ]
    protocolo = models.CharField(max_length=20, unique=True, default=gerar_protocolo_cotacao, editable=False)
    organizacao = models.CharField("empresa / órgão", max_length=160)
    cnpj = models.CharField("CNPJ", max_length=20, blank=True, validators=[validar_cnpj])
    tipo = models.CharField("tipo de cliente", max_length=20, choices=TIPOS)
    cidade = models.CharField("cidade de entrega", max_length=80)
    uf = models.CharField("UF", max_length=2, choices=UFS, default="BA")
    linhas = models.ManyToManyField(Linha, verbose_name="linhas de interesse", blank=True)
    itens_livres = models.TextField("outros itens", blank=True,
                                    help_text="Itens que não estão no catálogo: um por linha, com quantidade.")
    modalidade = models.CharField("modalidade", max_length=12, choices=MODALIDADES, default="direta")
    prazo = models.CharField("prazo desejado", max_length=20, choices=PRAZOS, default="15")
    responsavel = models.CharField("nome do responsável", max_length=120)
    cargo = models.CharField("cargo / setor", max_length=120, blank=True)
    email = models.EmailField()
    telefone = models.CharField(max_length=40)
    mensagem = models.TextField("observações", blank=True)
    status = models.CharField(max_length=12, choices=STATUS, default="nova")
    valor_estimado = models.DecimalField("valor da proposta (R$)", max_digits=14, decimal_places=2,
                                         null=True, blank=True, help_text="Uso interno.")
    resposta = models.TextField("mensagem ao cliente", blank=True,
                                help_text="Aparece para o cliente ao acompanhar a cotação pelo protocolo.")
    observacoes = models.TextField("observações internas", blank=True)
    criado_em = models.DateTimeField("recebida em", auto_now_add=True)
    atualizado_em = models.DateTimeField("atualizada em", auto_now=True)

    class Meta:
        verbose_name = "cotação"
        verbose_name_plural = "🧾 Cotações recebidas"
        ordering = ["-criado_em"]

    def __str__(self):
        return f"{self.protocolo} — {self.organizacao}"

    def save(self, *args, **kwargs):
        if self.cnpj:
            self.cnpj = formatar_cnpj(self.cnpj)
        super().save(*args, **kwargs)

    @property
    def total_itens(self):
        return self.itens.count() + len(linhas_de(self.itens_livres))

    @property
    def etapa(self):
        """Posição na linha do tempo pública (0 a 3)."""
        return {"nova": 0, "analise": 1, "enviada": 2, "aprovada": 3, "entregue": 3}.get(self.status, -1)


class ItemCotacao(models.Model):
    cotacao = models.ForeignKey(Cotacao, on_delete=models.CASCADE, related_name="itens")
    produto = models.ForeignKey(Produto, null=True, blank=True, on_delete=models.SET_NULL, related_name="cotacoes")
    descricao = models.CharField("item", max_length=200)
    quantidade = models.PositiveIntegerField("quantidade", default=1, validators=[MinValueValidator(1)])
    unidade = models.CharField("unidade", max_length=10, default="un")

    class Meta:
        verbose_name = "item"
        verbose_name_plural = "itens"

    def __str__(self):
        return f"{self.quantidade} {self.unidade} — {self.descricao}"


# --------------------------------------------------------------------------- Compras públicas
class Licitacao(models.Model):
    """Sessão pública de licitação ou ata de registro de preços da Opexor."""

    MODALIDADES = [
        ("pregao-eletronico", "Pregão eletrônico"),
        ("pregao-presencial", "Pregão presencial"),
        ("concorrencia", "Concorrência"),
        ("dispensa", "Dispensa eletrônica"),
        ("cotacao", "Cotação / pesquisa de preços"),
    ]
    SITUACOES = [
        ("prevista", "Sessão prevista"),
        ("disputa", "Em disputa"),
        ("homologada", "Homologada — ata vigente"),
        ("encerrada", "Encerrada"),
    ]
    titulo = models.CharField("objeto (resumo)", max_length=180)
    slug = models.SlugField(max_length=200, unique=True, blank=True)
    orgao = models.CharField("órgão comprador", max_length=180)
    modalidade = models.CharField("modalidade", max_length=20, choices=MODALIDADES, default="pregao-eletronico")
    numero = models.CharField("número do processo/edital", max_length=60, blank=True, help_text="Ex.: PE 012/2026")
    resumo = models.CharField("resumo", max_length=260)
    objeto = models.TextField("objeto completo / itens", blank=True, help_text="Linha em branco separa parágrafos.")
    linhas = models.ManyToManyField(Linha, verbose_name="linhas envolvidas", blank=True, related_name="licitacoes")
    inicio = models.DateTimeField("data e hora da sessão")
    cidade = models.CharField("cidade do órgão", max_length=80)
    uf = models.CharField("UF", max_length=2, choices=UFS, default="BA")
    portal = models.CharField("portal / local", max_length=120, blank=True, help_text="Ex.: Compras.gov.br, BLL, BNC…")
    link_edital = models.URLField("link do edital", blank=True)
    situacao = models.CharField("situação", max_length=12, choices=SITUACOES, default="prevista")
    aceita_adesao = models.BooleanField("ata aceita adesão de outros órgãos (carona)", default=False)
    vigencia_ata = models.DateField("ata vigente até", null=True, blank=True)
    destaque = models.BooleanField("destacar na página inicial", default=True)
    publicado = models.BooleanField("publicado", default=True)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "licitação / ata"
        verbose_name_plural = "🏛️ Compras públicas (licitações e atas)"
        ordering = ["inicio"]

    def __str__(self):
        return f"{self.titulo} — {self.orgao}"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slug_unico(self, f"{self.titulo}-{self.cidade}")
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("core:licitacao", args=[self.slug])

    @property
    def futura(self):
        return self.situacao in ("prevista", "disputa") and self.inicio >= timezone.now()

    @property
    def ata_aberta(self):
        return (self.aceita_adesao and self.situacao == "homologada" and self.vigencia_ata is not None
                and self.vigencia_ata >= timezone.localdate())

    @property
    def vigencia_pct(self):
        """Quanto da vigência da ata ainda resta (0–100), para a barra visual."""
        if not self.vigencia_ata:
            return 0
        inicio = timezone.localdate(self.inicio) if timezone.is_aware(self.inicio) else self.inicio.date()
        total = (self.vigencia_ata - inicio).days
        resta = (self.vigencia_ata - timezone.localdate()).days
        return max(0, min(100, round(resta * 100 / total))) if total > 0 else 0

    @classmethod
    def publicadas(cls):
        return cls.objects.filter(publicado=True)

    @classmethod
    def proximas(cls):
        return cls.publicadas().filter(situacao__in=("prevista", "disputa"),
                                       inicio__gte=timezone.now()).order_by("inicio")

    @classmethod
    def atas_abertas(cls):
        return cls.publicadas().filter(aceita_adesao=True, situacao="homologada",
                                       vigencia_ata__gte=timezone.localdate()).order_by("vigencia_ata")

    @classmethod
    def historico(cls):
        abertas = cls.atas_abertas().values("pk")
        return (cls.publicadas().exclude(pk__in=abertas)
                .exclude(situacao__in=("prevista", "disputa"), inicio__gte=timezone.now()).order_by("-inicio"))


class PedidoAdesao(models.Model):
    """Órgão que pede para aderir a uma ata de registro de preços da Opexor."""

    STATUS = [("novo", "Novo"), ("analise", "Em análise"), ("autorizado", "Anuência enviada"),
              ("recusado", "Não atendido")]
    licitacao = models.ForeignKey(Licitacao, verbose_name="ata", on_delete=models.CASCADE, related_name="adesoes")
    orgao = models.CharField("órgão interessado", max_length=180)
    cnpj = models.CharField("CNPJ do órgão", max_length=20, validators=[validar_cnpj])
    cidade = models.CharField(max_length=80)
    uf = models.CharField("UF", max_length=2, choices=UFS, default="BA")
    responsavel = models.CharField("responsável", max_length=120)
    cargo = models.CharField("cargo / setor", max_length=120, blank=True)
    email = models.EmailField()
    telefone = models.CharField(max_length=40)
    itens = models.TextField("itens e quantidades pretendidos", blank=True)
    status = models.CharField(max_length=12, choices=STATUS, default="novo")
    observacoes = models.TextField("observações internas", blank=True)
    criado_em = models.DateTimeField("recebido em", auto_now_add=True)

    class Meta:
        verbose_name = "pedido de adesão a ata"
        verbose_name_plural = "📝 Pedidos de adesão a atas"
        ordering = ["-criado_em"]

    def __str__(self):
        return f"{self.orgao} → {self.licitacao.titulo}"

    def save(self, *args, **kwargs):
        self.cnpj = formatar_cnpj(self.cnpj)
        super().save(*args, **kwargs)


# --------------------------------------------------------------------------- Fornecedores
class Demanda(Ordenavel):
    """O que a Opexor está buscando junto a fabricantes, distribuidores e representantes."""

    TIPOS = [
        ("recorrente", "Fornecimento recorrente"),
        ("pontual", "Compra pontual"),
        ("licitacao", "Item para licitação"),
        ("representacao", "Representação comercial"),
    ]
    titulo = models.CharField("título", max_length=160)
    slug = models.SlugField(max_length=180, unique=True, blank=True)
    linha = models.ForeignKey(Linha, null=True, blank=True, on_delete=models.SET_NULL, related_name="demandas")
    tipo = models.CharField(max_length=20, choices=TIPOS, default="recorrente")
    abrangencia = models.CharField("região de entrega / abrangência", max_length=120, default="Bahia")
    volume = models.CharField("volume estimado", max_length=120, blank=True, help_text="Ex.: 800 resmas/mês")
    resumo = models.CharField("resumo", max_length=260)
    descricao = models.TextField("detalhes", blank=True)
    requisitos = models.TextField("requisitos", blank=True, help_text="Um por linha.")
    prazo = models.DateField("receber propostas até", null=True, blank=True)
    destaque = models.BooleanField("destacar", default=True)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta(Ordenavel.Meta):
        verbose_name = "demanda para fornecedores"
        verbose_name_plural = "🔎 Demandas para fornecedores"

    def __str__(self):
        return self.titulo

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slug_unico(self, self.titulo)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("core:demanda", args=[self.slug])

    @property
    def lista_requisitos(self):
        return linhas_de(self.requisitos)

    @classmethod
    def abertas(cls):
        hoje = timezone.localdate()
        return (cls.objects.filter(ativo=True)
                .filter(models.Q(prazo__isnull=True) | models.Q(prazo__gte=hoje))
                .select_related("linha"))


class CadastroFornecedor(models.Model):
    TIPOS = [
        ("fabricante", "Fabricante / indústria"),
        ("distribuidor", "Distribuidor / atacadista"),
        ("importador", "Importador"),
        ("representante", "Representante comercial"),
        ("servicos", "Prestador de serviços / logística"),
    ]
    STATUS = [
        ("novo", "Novo"),
        ("analise", "Em análise"),
        ("homologado", "Homologado"),
        ("inativo", "Inativo / recusado"),
    ]
    demanda = models.ForeignKey(Demanda, null=True, blank=True, on_delete=models.SET_NULL, related_name="cadastros")
    razao_social = models.CharField("razão social", max_length=180)
    cnpj = models.CharField("CNPJ", max_length=20, validators=[validar_cnpj])
    tipo = models.CharField("perfil", max_length=20, choices=TIPOS, default="fabricante")
    linhas = models.ManyToManyField(Linha, verbose_name="linhas que atende", blank=True)
    marcas = models.CharField("marcas que fabrica/representa", max_length=200, blank=True)
    cidade = models.CharField(max_length=80)
    uf = models.CharField("UF", max_length=2, choices=UFS, default="BA")
    contato = models.CharField("nome do contato", max_length=120)
    email = models.EmailField()
    telefone = models.CharField(max_length=40)
    site = models.URLField("site", blank=True)
    catalogo = models.FileField("catálogo / tabela", upload_to="fornecedores/%Y/%m/", blank=True,
                                validators=[CATALOGO_VALIDATOR])
    mensagem = models.TextField(blank=True)
    status = models.CharField(max_length=12, choices=STATUS, default="novo")
    observacoes = models.TextField("observações internas", blank=True)
    criado_em = models.DateTimeField("enviado em", auto_now_add=True)

    class Meta:
        verbose_name = "cadastro de fornecedor"
        verbose_name_plural = "🚚 Cadastros de fornecedores"
        ordering = ["-criado_em"]

    def __str__(self):
        return f"{self.razao_social} — {self.cnpj}"

    def save(self, *args, **kwargs):
        self.cnpj = formatar_cnpj(self.cnpj)
        super().save(*args, **kwargs)


# --------------------------------------------------------------------------- Conteúdo
class Conteudo(models.Model):
    CATEGORIAS = [
        ("compras", "Gestão de compras"),
        ("publico", "Compras públicas"),
        ("produtos", "Produtos e tecnologia"),
        ("institucional", "Institucional"),
    ]
    titulo = models.CharField("título", max_length=200)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    categoria = models.CharField(max_length=20, choices=CATEGORIAS, default="institucional")
    capa = models.ImageField("imagem de capa", upload_to="conteudos/", blank=True)
    resumo = models.CharField("resumo", max_length=300)
    corpo = models.TextField("texto", help_text="Linha em branco separa parágrafos.")
    publicado = models.BooleanField("publicado", default=True)
    data = models.DateTimeField("data de publicação", default=timezone.now)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "conteúdo"
        verbose_name_plural = "📰 Conteúdos e notícias"
        ordering = ["-data"]

    def __str__(self):
        return self.titulo

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slug_unico(self, self.titulo, limite=200)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("core:conteudo", args=[self.slug])

    @property
    def minutos_leitura(self):
        return max(1, round(len(self.corpo.split()) / 200))


class Pergunta(Ordenavel):
    LOCAIS = [
        ("clientes", "Empresas e clientes"),
        ("publico", "Órgãos públicos"),
        ("fornecedores", "Fornecedores"),
    ]
    local = models.CharField("público", max_length=20, choices=LOCAIS, default="clientes")
    pergunta = models.CharField(max_length=220)
    resposta = models.TextField()

    class Meta(Ordenavel.Meta):
        verbose_name = "pergunta frequente"
        verbose_name_plural = "❓ Perguntas frequentes"

    def __str__(self):
        return self.pergunta


class ImagemGaleria(Ordenavel):
    imagem = models.ImageField("imagem", upload_to="galeria/")
    titulo = models.CharField("legenda", max_length=160, blank=True)

    class Meta(Ordenavel.Meta):
        verbose_name = "foto"
        verbose_name_plural = "📷 Galeria de fotos"

    def __str__(self):
        return self.titulo or f"Imagem {self.pk}"


class Documento(Ordenavel):
    CATEGORIAS = [
        ("habilitacao", "Habilitação / certidões"),
        ("institucional", "Institucional"),
        ("etica", "Ética e compliance"),
        ("fornecedores", "Para fornecedores"),
    ]
    titulo = models.CharField("título", max_length=160)
    categoria = models.CharField("categoria", max_length=20, choices=CATEGORIAS, default="habilitacao")
    arquivo = models.FileField("arquivo", upload_to="documentos/", blank=True, validators=[DOC_VALIDATOR])
    link = models.URLField("ou link externo", blank=True)
    emissao = models.DateField("emitido em", null=True, blank=True)
    validade = models.DateField("válido até", null=True, blank=True,
                                help_text="Certidões vencidas saem do site automaticamente e ficam destacadas no painel.")

    class Meta(Ordenavel.Meta):
        verbose_name = "documento"
        verbose_name_plural = "📄 Documentos e certidões"

    def __str__(self):
        return self.titulo

    @property
    def url(self):
        return self.arquivo.url if self.arquivo else (self.link or "#")

    @property
    def vencido(self):
        return self.validade is not None and self.validade < timezone.localdate()

    @property
    def dias_restantes(self):
        return (self.validade - timezone.localdate()).days if self.validade else None

    @classmethod
    def publicos(cls, categoria):
        hoje = timezone.localdate()
        return (cls.objects.filter(ativo=True, categoria=categoria)
                .filter(models.Q(validade__isnull=True) | models.Q(validade__gte=hoje)))

    @classmethod
    def vencendo(cls, dias):
        hoje = timezone.localdate()
        return cls.objects.filter(ativo=True, validade__isnull=False,
                                  validade__lte=hoje + timedelta(days=dias)).order_by("validade")


# --------------------------------------------------------------------------- Formulários recebidos
class MensagemContato(models.Model):
    nome = models.CharField(max_length=120)
    email = models.EmailField()
    telefone = models.CharField(max_length=40, blank=True)
    assunto = models.CharField(max_length=160, blank=True)
    mensagem = models.TextField()
    lida = models.BooleanField("lida", default=False)
    criado_em = models.DateTimeField("recebida em", auto_now_add=True)

    class Meta:
        verbose_name = "mensagem de contato"
        verbose_name_plural = "✉️ Mensagens de contato"
        ordering = ["-criado_em"]

    def __str__(self):
        return f"{self.nome} — {self.assunto or self.mensagem[:40]}"


def gerar_protocolo():
    return timezone.now().strftime("%Y%m") + "-" + secrets.token_hex(3).upper()


class Denuncia(models.Model):
    CATEGORIAS = [
        ("conduta", "Conduta antiética"),
        ("assedio", "Assédio moral ou sexual"),
        ("discriminacao", "Discriminação"),
        ("fraude", "Fraude, corrupção ou conluio em licitação"),
        ("conflito", "Conflito de interesses"),
        ("fornecedor", "Conduta de fornecedor ou parceiro"),
        ("dados", "Privacidade e dados pessoais"),
        ("outros", "Outros"),
    ]
    STATUS = [("recebida", "Recebida"), ("apuracao", "Em apuração"), ("concluida", "Concluída")]
    protocolo = models.CharField(max_length=20, unique=True, default=gerar_protocolo, editable=False)
    categoria = models.CharField(max_length=20, choices=CATEGORIAS, default="conduta")
    relato = models.TextField()
    anonima = models.BooleanField("anônima", default=True)
    nome = models.CharField(max_length=120, blank=True)
    contato = models.CharField(max_length=160, blank=True)
    status = models.CharField(max_length=12, choices=STATUS, default="recebida")
    resposta = models.TextField("resposta ao relator", blank=True, help_text="Aparece para quem consultar o protocolo.")
    criado_em = models.DateTimeField("recebida em", auto_now_add=True)

    class Meta:
        verbose_name = "relato"
        verbose_name_plural = "🛡️ Canal de ética"
        ordering = ["-criado_em"]

    def __str__(self):
        return f"#{self.protocolo} — {self.get_categoria_display()}"
