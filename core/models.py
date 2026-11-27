"""Modelos de conteúdo do site da Opexor.

Tudo que aparece no site pode ser editado pelo painel (/painel/): textos das seções,
soluções (linhas de fornecimento), etapas do fluxo, diferenciais, avisos (seção, faixa
ou modal), documentos de habilitação, notícias e vagas. Os formulários enviados pelo
site — cotações, cadastro de fornecedores, candidaturas, contato e canal de ética —
também ficam salvos aqui.
"""
import secrets
from datetime import timedelta

from django.core.validators import FileExtensionValidator, MinValueValidator
from django.db import models
from django.urls import reverse
from django.utils import timezone
from django.utils.text import slugify

from .storage import privado
from .validators import formatar_cnpj, validar_cnpj

DOC_VALIDATOR = FileExtensionValidator(["pdf", "doc", "docx", "odt", "jpg", "jpeg", "png"])
PLANILHA_VALIDATOR = FileExtensionValidator(
    ["pdf", "doc", "docx", "odt", "xls", "xlsx", "ods", "csv", "jpg", "jpeg", "png"])

UFS = [(uf, uf) for uf in (
    "AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO").split()]

ICONES = [
    ("informatica", "Informática / computador"),
    ("suprimentos", "Suprimentos / toner"),
    ("escritorio", "Escritório / papelaria"),
    ("moveis", "Móveis / cadeira"),
    ("livros", "Livros / publicações"),
    ("maquinas", "Máquinas / engrenagem"),
    ("utilidades", "Utilidades / caixa"),
    ("representacao", "Representação / aperto de mãos"),
    ("consultoria", "Consultoria / gráfico"),
    ("compras", "Compras / carrinho"),
    ("contratos", "Contratos / documento"),
    ("fornecedores", "Fornecedores / caminhão"),
    ("operacoes", "Operações / painel"),
    ("governo", "Setor público / prédio"),
    ("empresa", "Empresa / escritório"),
    ("educacao", "Educação / capelo"),
    ("saude", "Saúde / cruz"),
    ("escudo", "Segurança / escudo"),
    ("relogio", "Agilidade / relógio"),
    ("alvo", "Precisão / alvo"),
    ("rede", "Rede / conexões"),
    ("selo", "Qualidade / selo"),
]


def _slug_unico(instancia, base, campo="slug", limite=150):
    base = (slugify(base)[:limite] or instancia.__class__.__name__.lower())
    slug, n = base, 2
    Model = instancia.__class__
    while Model.objects.filter(**{campo: slug}).exclude(pk=instancia.pk).exists():
        slug, n = f"{base}-{n}", n + 1
    return slug


def _lista(texto):
    return [i.strip(" -•;") for i in (texto or "").splitlines() if i.strip(" -•;")]


class Ordenavel(models.Model):
    ordem = models.PositiveIntegerField("ordem", default=0, help_text="Menor aparece primeiro.")
    ativo = models.BooleanField("ativo/visível", default=True)

    class Meta:
        abstract = True
        ordering = ["ordem", "id"]


# =========================================================================== Configuração
class ConfiguracaoSite(models.Model):
    """Registro único com os dados gerais da empresa."""

    nome = models.CharField("nome fantasia", max_length=120, default="Opexor")
    razao_social = models.CharField("razão social", max_length=160,
                                    default="Opexor Comércio Atacadista Ltda")
    cnpj = models.CharField("CNPJ", max_length=20, default="63.140.219/0001-06",
                            validators=[validar_cnpj])
    slogan = models.CharField("slogan", max_length=200,
                              default="Compras, contratos, fornecedores e operações em um único fluxo")
    logo = models.FileField("logo (fundo claro)", upload_to="site/", blank=True,
                            validators=[FileExtensionValidator(["svg", "png", "webp"])],
                            help_text="Deixe vazio para usar a logo oficial do manual da marca.")
    logo_branca = models.FileField("logo (fundo escuro)", upload_to="site/", blank=True,
                                   validators=[FileExtensionValidator(["svg", "png", "webp"])])
    telefone = models.CharField("telefone", max_length=40, default="(77) 8101-9708")
    whatsapp = models.CharField("WhatsApp (só números, com DDI)", max_length=20, blank=True,
                                help_text="Ex.: 5577981019708. Exibe o botão flutuante do WhatsApp.")
    email = models.EmailField("e-mail", default="contato@opexor.com.br")
    email_recebimento = models.EmailField(
        "e-mail que recebe formulários", blank=True,
        help_text="Opcional. Exige SMTP configurado no servidor.")
    logradouro = models.CharField("logradouro e número", max_length=160,
                                  default="Av. Olívia Flores, 286, Sala 505")
    bairro = models.CharField(max_length=80, default="Candeias")
    cidade = models.CharField(max_length=80, default="Vitória da Conquista")
    uf = models.CharField("UF", max_length=2, choices=UFS, default="BA")
    cep = models.CharField("CEP", max_length=10, default="45028-100")
    mapa_embed = models.URLField(
        "link de incorporação do Google Maps", blank=True, max_length=800,
        help_text="Google Maps → Compartilhar → Incorporar mapa → copie só o link do src. "
                  "Vazio = mapa gerado pelo endereço.")
    horario = models.CharField("horário de atendimento", max_length=120,
                               default="Segunda a sexta, 8h às 18h")
    prazo_resposta = models.CharField("prazo de resposta de cotações", max_length=80,
                                      default="até 1 dia útil",
                                      help_text="Aparece na página de cotação.")
    instagram = models.URLField(blank=True)
    linkedin = models.URLField(blank=True)
    facebook = models.URLField(blank=True)
    youtube = models.URLField(blank=True)
    meta_descricao = models.CharField(
        "descrição para o Google", max_length=300,
        default="Opexor: fornecimento atacadista para empresas e órgãos públicos — informática, "
                "suprimentos, papelaria, mobiliário, livros e equipamentos — com cotação online, "
                "gestão de contratos e consultoria. Vitória da Conquista/BA.")
    palavras_chave = models.CharField(
        "palavras-chave", max_length=300, blank=True,
        default="atacadista, fornecedor de órgãos públicos, licitação, material de escritório, "
                "equipamentos de informática, mobiliário corporativo, Vitória da Conquista")
    codigo_analytics = models.CharField(
        "ID do Google Analytics (GA4)", max_length=30, blank=True,
        help_text="Ex.: G-XXXXXXX. Vazio = sem rastreamento.")
    verificacao_google = models.CharField(
        "código de verificação do Google Search Console", max_length=120, blank=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "configuração do site"
        verbose_name_plural = "⚙️ Configurações do site"

    def __str__(self):
        return "Configurações gerais"

    def save(self, *args, **kwargs):
        self.pk = 1
        self.cnpj = formatar_cnpj(self.cnpj)
        super().save(*args, **kwargs)

    @classmethod
    def carregar(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    @property
    def telefone_link(self):
        return "".join(c for c in self.telefone if c.isdigit() or c == "+")

    @property
    def endereco(self):
        return f"{self.logradouro} — {self.bairro}, {self.cidade}/{self.uf} · CEP {self.cep}"

    @property
    def endereco_mapa(self):
        return f"{self.logradouro}, {self.bairro}, {self.cidade} - {self.uf}, {self.cep}"


# =========================================================================== Seções de texto
class Secao(models.Model):
    """Bloco de texto editável. Cada seção do site tem uma chave fixa."""

    PAGINAS = [
        ("home", "Página inicial"),
        ("sobre", "Sobre"),
        ("solucoes", "Soluções"),
        ("setor-publico", "Setor público"),
        ("cotacao", "Cotação online"),
        ("fornecedores", "Seja fornecedor"),
        ("carreiras", "Carreiras"),
        ("noticias", "Notícias"),
        ("contato", "Contato"),
        ("etica", "Canal de ética"),
        ("privacidade", "Privacidade (LGPD)"),
    ]
    chave = models.SlugField("identificador", max_length=60, unique=True,
                             help_text="Usado pelo site para localizar o bloco. Não altere.")
    pagina = models.CharField("página", max_length=30, choices=PAGINAS, default="home")
    nome = models.CharField("nome interno", max_length=120)
    sobretitulo = models.CharField("sobretítulo (texto pequeno)", max_length=120, blank=True)
    titulo = models.CharField("título", max_length=200, blank=True)
    destaque = models.CharField("trecho em destaque no título", max_length=80, blank=True,
                                help_text="Trecho do título que aparece em turquesa.")
    subtitulo = models.CharField("subtítulo", max_length=300, blank=True)
    texto = models.TextField("texto", blank=True,
                             help_text="Deixe uma linha em branco para separar parágrafos.")
    itens = models.TextField("lista de itens", blank=True, help_text="Um item por linha.")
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
        return _lista(self.itens)


# =========================================================================== Avisos
class Aviso(Ordenavel):
    """Aviso que pode aparecer dentro de uma seção, numa faixa no topo ou em uma janela (modal)."""

    TIPOS = [
        ("comercial", "🛒 Comercial / Promoção"),
        ("licitacao", "🏛️ Licitação / Edital"),
        ("fornecedor", "🤝 Fornecedores"),
        ("vagas", "💼 Vagas"),
        ("informativo", "ℹ️ Informativo"),
        ("urgente", "⚠️ Urgente"),
    ]
    FORMATOS = [
        ("secao", "Cartão dentro da seção escolhida"),
        ("modal", "Janela (modal) ao abrir a página"),
        ("faixa", "Faixa fina no topo do site"),
    ]
    LOCAIS = [
        ("todas", "Todas as páginas"),
        ("home", "Início — logo abaixo do banner"),
        ("home-solucoes", "Início — seção Soluções"),
        ("sobre", "Sobre"),
        ("solucoes", "Soluções"),
        ("setor-publico", "Setor público"),
        ("cotacao", "Cotação online"),
        ("fornecedores", "Seja fornecedor"),
        ("carreiras", "Carreiras"),
        ("noticias", "Notícias"),
        ("contato", "Contato"),
    ]
    FREQUENCIAS = [
        ("sessao", "Uma vez por visita"),
        ("sempre", "Sempre que abrir a página"),
        ("uma-vez", "Só uma vez por visitante"),
    ]

    tipo = models.CharField("tipo", max_length=20, choices=TIPOS, default="informativo")
    formato = models.CharField("como exibir", max_length=10, choices=FORMATOS, default="secao")
    local = models.CharField("onde exibir", max_length=20, choices=LOCAIS, default="home")
    titulo = models.CharField("título", max_length=160)
    texto = models.TextField("texto", blank=True)
    imagem = models.ImageField("imagem", upload_to="avisos/", blank=True)
    botao_texto = models.CharField("texto do botão", max_length=60, blank=True)
    botao_link = models.CharField("link do botão", max_length=300, blank=True)
    vaga = models.ForeignKey("Vaga", verbose_name="vaga relacionada", null=True, blank=True,
                             on_delete=models.SET_NULL, related_name="avisos",
                             help_text="Se escolher uma vaga, o botão leva para ela.")
    anexo = models.FileField("anexo (PDF/edital)", upload_to="avisos/", blank=True,
                             validators=[DOC_VALIDATOR])
    inicio = models.DateTimeField("mostrar a partir de", default=timezone.now)
    fim = models.DateTimeField("mostrar até", null=True, blank=True,
                               help_text="Vazio = sem data para sair do ar.")
    frequencia = models.CharField("frequência do modal", max_length=10, choices=FREQUENCIAS,
                                  default="sessao")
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
        if self.vaga_id:
            return self.vaga.get_absolute_url()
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
                .select_related("vaga"))


# =========================================================================== Conteúdo institucional
class Solucao(Ordenavel):
    """Linha de fornecimento / serviço (ex.: Informática, Papelaria, Consultoria)."""

    titulo = models.CharField("título", max_length=120)
    slug = models.SlugField(max_length=140, unique=True, blank=True)
    icone = models.CharField("ícone", max_length=20, choices=ICONES, default="utilidades")
    resumo = models.CharField("resumo (cartão)", max_length=220)
    descricao = models.TextField("descrição completa", blank=True)
    itens = models.TextField(
        "itens fornecidos", blank=True,
        help_text="Um por linha. Cada item vira um botão “adicionar à cotação”.")
    aplicacoes = models.TextField("para quem / aplicações", blank=True, help_text="Um por linha.")
    cnae = models.CharField("CNAE relacionado", max_length=200, blank=True,
                            help_text="Ex.: 46.51-6-01 — Comércio atacadista de equipamentos de informática")
    imagem = models.ImageField("imagem (opcional)", upload_to="solucoes/", blank=True)
    servico = models.BooleanField("é serviço (não produto)", default=False,
                                  help_text="Serviços aparecem separados das linhas de produtos.")
    destaque = models.BooleanField("mostrar na página inicial", default=True)

    class Meta(Ordenavel.Meta):
        verbose_name = "solução / linha de fornecimento"
        verbose_name_plural = "📦 Soluções (linhas de fornecimento)"

    def __str__(self):
        return self.titulo

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = _slug_unico(self, self.titulo)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("core:solucao", args=[self.slug])

    @property
    def lista_itens(self):
        return _lista(self.itens)

    @property
    def lista_aplicacoes(self):
        return _lista(self.aplicacoes)


class Etapa(Ordenavel):
    """Etapas do fluxo Opexor (Compras → Contratos → Fornecedores → Operações)."""

    titulo = models.CharField("título", max_length=60)
    icone = models.CharField("ícone", max_length=20, choices=ICONES, default="compras")
    resumo = models.CharField("resumo", max_length=220)
    itens = models.TextField("o que inclui", blank=True, help_text="Um por linha.")

    class Meta(Ordenavel.Meta):
        verbose_name = "etapa do fluxo"
        verbose_name_plural = "🔄 Etapas do fluxo"

    def __str__(self):
        return self.titulo

    @property
    def lista(self):
        return _lista(self.itens)


class Diferencial(Ordenavel):
    titulo = models.CharField("título", max_length=100)
    resumo = models.CharField("texto", max_length=240)
    icone = models.CharField("ícone", max_length=20, choices=ICONES, default="selo")

    class Meta(Ordenavel.Meta):
        verbose_name = "diferencial"
        verbose_name_plural = "⭐ Diferenciais"

    def __str__(self):
        return self.titulo


class Segmento(Ordenavel):
    """Quem a Opexor atende (órgãos públicos, empresas, escolas...)."""

    titulo = models.CharField("título", max_length=100)
    resumo = models.CharField("texto", max_length=240)
    icone = models.CharField("ícone", max_length=20, choices=ICONES, default="empresa")

    class Meta(Ordenavel.Meta):
        verbose_name = "segmento atendido"
        verbose_name_plural = "🏢 Segmentos atendidos"

    def __str__(self):
        return self.titulo


class Numero(Ordenavel):
    """Contadores animados."""

    valor = models.PositiveIntegerField("número")
    prefixo = models.CharField(max_length=10, blank=True)
    sufixo = models.CharField(max_length=10, blank=True, help_text="Ex.: +, %, h")
    rotulo = models.CharField("legenda", max_length=80)

    class Meta(Ordenavel.Meta):
        verbose_name = "número em destaque"
        verbose_name_plural = "📈 Números em destaque"

    def __str__(self):
        return f"{self.prefixo}{self.valor}{self.sufixo} {self.rotulo}"


class Documento(Ordenavel):
    """Documentos públicos: habilitação para licitações, políticas, catálogos."""

    CATEGORIAS = [
        ("habilitacao", "Habilitação (certidões e cadastros)"),
        ("politica", "Políticas e códigos"),
        ("catalogo", "Catálogos e apresentações"),
        ("outros", "Outros"),
    ]
    titulo = models.CharField("título", max_length=160)
    categoria = models.CharField("categoria", max_length=12, choices=CATEGORIAS, default="habilitacao")
    descricao = models.CharField("descrição curta", max_length=200, blank=True)
    arquivo = models.FileField("arquivo", upload_to="documentos/", blank=True, validators=[DOC_VALIDATOR])
    link = models.URLField("ou link externo", blank=True)
    emissao = models.DateField("data de emissão", null=True, blank=True)
    validade = models.DateField("válido até", null=True, blank=True,
                                help_text="O site mostra automaticamente se está válido ou vencido.")
    publico = models.BooleanField("disponível para download", default=True,
                                  help_text="Desmarque para só listar o documento, sem o arquivo.")

    class Meta(Ordenavel.Meta):
        verbose_name = "documento"
        verbose_name_plural = "📄 Documentos (habilitação, políticas)"

    def __str__(self):
        return self.titulo

    @property
    def url(self):
        if not self.publico:
            return ""
        return self.arquivo.url if self.arquivo else self.link

    @property
    def situacao(self):
        if not self.validade:
            return "sem-validade"
        hoje = timezone.localdate()
        if self.validade < hoje:
            return "vencido"
        if self.validade <= hoje + timedelta(days=15):
            return "vencendo"
        return "valido"

    @property
    def dias_restantes(self):
        return (self.validade - timezone.localdate()).days if self.validade else None


class Noticia(models.Model):
    CATEGORIAS = [
        ("novidades", "Novidades"),
        ("compras-publicas", "Compras públicas"),
        ("gestao", "Gestão e eficiência"),
        ("produtos", "Produtos e tendências"),
    ]
    titulo = models.CharField("título", max_length=200)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    categoria = models.CharField(max_length=20, choices=CATEGORIAS, default="novidades")
    capa = models.ImageField("imagem de capa", upload_to="noticias/", blank=True,
                             help_text="Opcional. Sem capa, o site usa a textura da marca.")
    resumo = models.CharField("resumo", max_length=300)
    conteudo = models.TextField(
        "conteúdo", help_text="Linha em branco separa parágrafos. Linhas começando com ## viram subtítulos "
                              "e com - viram lista.")
    publicado = models.BooleanField("publicado", default=True)
    data = models.DateTimeField("data de publicação", default=timezone.now)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "notícia"
        verbose_name_plural = "📰 Notícias e conteúdos"
        ordering = ["-data"]

    def __str__(self):
        return self.titulo

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = _slug_unico(self, self.titulo, limite=200)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("core:noticia", args=[self.slug])

    @property
    def tempo_leitura(self):
        return max(1, round(len(self.conteudo.split()) / 200))


# =========================================================================== Carreiras
class Vaga(Ordenavel):
    REGIMES = [
        ("clt", "CLT"),
        ("estagio", "Estágio"),
        ("pj", "PJ / Prestador"),
        ("temporario", "Temporário"),
        ("cadastro-reserva", "Cadastro reserva"),
    ]
    MODALIDADES = [("presencial", "Presencial"), ("hibrido", "Híbrido"), ("remoto", "Remoto")]
    titulo = models.CharField("cargo", max_length=160)
    slug = models.SlugField(max_length=180, unique=True, blank=True)
    area = models.CharField("área", max_length=80, blank=True, help_text="Ex.: Comercial, Logística")
    local = models.CharField("local", max_length=120, default="Vitória da Conquista/BA")
    modalidade = models.CharField(max_length=12, choices=MODALIDADES, default="presencial")
    regime = models.CharField("regime", max_length=20, choices=REGIMES, default="clt")
    quantidade = models.PositiveIntegerField("nº de vagas", default=1)
    salario = models.CharField("salário / benefícios", max_length=160, blank=True)
    resumo = models.CharField("resumo", max_length=300)
    descricao = models.TextField("atividades", blank=True, help_text="Uma por linha.")
    requisitos = models.TextField("requisitos", blank=True, help_text="Um por linha.")
    prazo = models.DateField("inscrições até", null=True, blank=True)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta(Ordenavel.Meta):
        verbose_name = "vaga"
        verbose_name_plural = "💼 Vagas de emprego"

    def __str__(self):
        return self.titulo

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = _slug_unico(self, self.titulo)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("core:vaga", args=[self.slug])

    @property
    def local_exibicao(self):
        return self.local or "A definir"

    @property
    def lista_atividades(self):
        return _lista(self.descricao)

    @property
    def lista_requisitos(self):
        return _lista(self.requisitos)

    @classmethod
    def abertas(cls):
        hoje = timezone.localdate()
        return cls.objects.filter(ativo=True).filter(models.Q(prazo__isnull=True) | models.Q(prazo__gte=hoje))


# =========================================================================== Formulários recebidos
def gerar_protocolo(prefixo):
    return f"{prefixo}-{timezone.localdate():%y%m}-{secrets.token_hex(3).upper()}"


def protocolo_cotacao():
    return gerar_protocolo("OPX")


def protocolo_etica():
    return gerar_protocolo("ET")


class Cotacao(models.Model):
    TIPOS = [
        ("orgao", "Órgão público"),
        ("empresa", "Empresa"),
        ("instituicao", "Instituição de ensino / saúde / terceiro setor"),
        ("pessoa", "Pessoa física"),
    ]
    STATUS = [
        ("recebida", "Recebida"),
        ("analise", "Em análise"),
        ("proposta", "Proposta enviada"),
        ("aprovada", "Aprovada / em fornecimento"),
        ("concluida", "Concluída"),
        ("cancelada", "Cancelada"),
    ]
    ETAPAS_STATUS = ["recebida", "analise", "proposta", "aprovada", "concluida"]

    protocolo = models.CharField(max_length=20, unique=True, default=protocolo_cotacao, editable=False)
    tipo_cliente = models.CharField("tipo de cliente", max_length=12, choices=TIPOS, default="empresa")
    organizacao = models.CharField("empresa / órgão", max_length=160, blank=True)
    cnpj = models.CharField("CNPJ", max_length=20, blank=True, validators=[validar_cnpj])
    nome = models.CharField("responsável", max_length=120)
    email = models.EmailField("e-mail")
    telefone = models.CharField("telefone / WhatsApp", max_length=40)
    cidade = models.CharField(max_length=80, blank=True)
    uf = models.CharField("UF", max_length=2, choices=UFS, blank=True)
    prazo_desejado = models.DateField("entrega desejada até", null=True, blank=True)
    processo = models.CharField("nº do processo / pregão (se houver)", max_length=80, blank=True)
    observacoes = models.TextField("observações", blank=True)
    anexo = models.FileField("anexo (planilha, termo de referência, edital)", upload_to="cotacoes/%Y/%m/",
                             storage=privado, blank=True, validators=[PLANILHA_VALIDATOR])
    status = models.CharField(max_length=12, choices=STATUS, default="recebida")
    resposta = models.TextField("mensagem ao cliente", blank=True,
                                help_text="Aparece para quem acompanhar a cotação pelo protocolo.")
    valor_proposta = models.DecimalField("valor da proposta (R$)", max_digits=12, decimal_places=2,
                                         null=True, blank=True, help_text="Uso interno.")
    notas_internas = models.TextField("notas internas", blank=True)
    criado_em = models.DateTimeField("recebida em", auto_now_add=True)
    atualizado_em = models.DateTimeField("atualizada em", auto_now=True)

    class Meta:
        verbose_name = "cotação"
        verbose_name_plural = "🧾 Cotações recebidas"
        ordering = ["-criado_em"]

    def __str__(self):
        return f"{self.protocolo} — {self.organizacao or self.nome}"

    def save(self, *args, **kwargs):
        if self.cnpj:
            self.cnpj = formatar_cnpj(self.cnpj)
        super().save(*args, **kwargs)

    @property
    def passo(self):
        """Posição do status na linha do tempo pública (0..4); -1 se cancelada."""
        return self.ETAPAS_STATUS.index(self.status) if self.status in self.ETAPAS_STATUS else -1


class ItemCotacao(models.Model):
    UNIDADES = [
        ("un", "unidade"), ("cx", "caixa"), ("pct", "pacote"), ("resma", "resma"),
        ("kit", "kit"), ("par", "par"), ("m", "metro"), ("kg", "kg"), ("l", "litro"),
        ("serv", "serviço"),
    ]
    cotacao = models.ForeignKey(Cotacao, on_delete=models.CASCADE, related_name="itens")
    descricao = models.CharField("item / especificação", max_length=300)
    quantidade = models.DecimalField("qtd.", max_digits=12, decimal_places=2, default=1,
                                     validators=[MinValueValidator(0.01)])
    unidade = models.CharField("unid.", max_length=6, choices=UNIDADES, default="un")
    solucao = models.ForeignKey(Solucao, verbose_name="linha", null=True, blank=True,
                                on_delete=models.SET_NULL)

    class Meta:
        verbose_name = "item"
        verbose_name_plural = "itens"

    def __str__(self):
        return f"{self.quantidade:g} {self.unidade} — {self.descricao}"


class Fornecedor(models.Model):
    STATUS = [
        ("novo", "Novo"),
        ("avaliacao", "Em avaliação"),
        ("homologado", "Homologado"),
        ("inativo", "Não homologado / inativo"),
    ]
    razao_social = models.CharField("razão social", max_length=160)
    cnpj = models.CharField("CNPJ", max_length=20, validators=[validar_cnpj])
    contato = models.CharField("nome do contato", max_length=120)
    cargo = models.CharField(max_length=80, blank=True)
    email = models.EmailField("e-mail")
    telefone = models.CharField("telefone / WhatsApp", max_length=40)
    cidade = models.CharField(max_length=80)
    uf = models.CharField("UF", max_length=2, choices=UFS)
    site = models.URLField("site ou catálogo online", blank=True)
    linhas = models.ManyToManyField(Solucao, verbose_name="linhas que fornece", blank=True,
                                    related_name="fornecedores")
    tipo = models.CharField("perfil", max_length=12, default="distribuidor", choices=[
        ("fabricante", "Fabricante"), ("distribuidor", "Distribuidor / atacadista"),
        ("importador", "Importador"), ("servicos", "Prestador de serviços")])
    catalogo = models.FileField("catálogo / tabela", upload_to="fornecedores/", blank=True, storage=privado,
                                validators=[PLANILHA_VALIDATOR])
    mensagem = models.TextField("apresentação", blank=True)
    status = models.CharField(max_length=12, choices=STATUS, default="novo")
    observacoes = models.TextField("observações internas", blank=True)
    criado_em = models.DateTimeField("cadastrado em", auto_now_add=True)

    class Meta:
        verbose_name = "fornecedor"
        verbose_name_plural = "🚚 Fornecedores cadastrados"
        ordering = ["-criado_em"]

    def __str__(self):
        return f"{self.razao_social} ({self.cnpj})"

    def save(self, *args, **kwargs):
        self.cnpj = formatar_cnpj(self.cnpj)
        super().save(*args, **kwargs)


class Candidatura(models.Model):
    STATUS = [
        ("nova", "Nova"),
        ("analise", "Em análise"),
        ("entrevista", "Entrevista"),
        ("aprovada", "Aprovada"),
        ("reprovada", "Não selecionada"),
    ]
    vaga = models.ForeignKey(Vaga, verbose_name="vaga", null=True, blank=True,
                             on_delete=models.SET_NULL, related_name="candidaturas")
    nome = models.CharField(max_length=120)
    email = models.EmailField()
    telefone = models.CharField(max_length=40)
    cidade = models.CharField(max_length=120, blank=True)
    linkedin = models.URLField("LinkedIn", blank=True)
    curriculo = models.FileField(
        "currículo", upload_to="curriculos/%Y/%m/", storage=privado,
        validators=[FileExtensionValidator(["pdf", "doc", "docx", "odt"])], blank=True)
    mensagem = models.TextField(blank=True)
    status = models.CharField(max_length=12, choices=STATUS, default="nova")
    observacoes = models.TextField("observações internas", blank=True)
    criado_em = models.DateTimeField("enviada em", auto_now_add=True)

    class Meta:
        verbose_name = "candidatura"
        verbose_name_plural = "🪪 Candidaturas recebidas"
        ordering = ["-criado_em"]

    def __str__(self):
        return f"{self.nome} → {self.vaga or 'Banco de talentos'}"


class MensagemContato(models.Model):
    ASSUNTOS = [
        ("comercial", "Comercial / orçamento"),
        ("licitacao", "Licitações e contratos"),
        ("consultoria", "Consultoria em gestão"),
        ("pos-venda", "Pós-venda / entrega"),
        ("outros", "Outros assuntos"),
    ]
    nome = models.CharField(max_length=120)
    email = models.EmailField()
    telefone = models.CharField(max_length=40, blank=True)
    empresa = models.CharField("empresa / órgão", max_length=160, blank=True)
    assunto = models.CharField(max_length=20, choices=ASSUNTOS, default="comercial")
    mensagem = models.TextField()
    lida = models.BooleanField("lida", default=False)
    criado_em = models.DateTimeField("recebida em", auto_now_add=True)

    class Meta:
        verbose_name = "mensagem de contato"
        verbose_name_plural = "✉️ Mensagens de contato"
        ordering = ["-criado_em"]

    def __str__(self):
        return f"{self.nome} — {self.get_assunto_display()}"


class Denuncia(models.Model):
    CATEGORIAS = [
        ("conduta", "Conduta antiética"),
        ("fraude", "Fraude, corrupção ou suborno"),
        ("licitacao", "Irregularidade em licitação ou contrato"),
        ("conflito", "Conflito de interesses"),
        ("assedio", "Assédio moral ou sexual"),
        ("discriminacao", "Discriminação"),
        ("dados", "Vazamento ou uso indevido de dados"),
        ("outros", "Outros"),
    ]
    STATUS = [("recebida", "Recebida"), ("apuracao", "Em apuração"), ("concluida", "Concluída")]
    protocolo = models.CharField(max_length=20, unique=True, default=protocolo_etica, editable=False)
    categoria = models.CharField(max_length=20, choices=CATEGORIAS, default="conduta")
    relato = models.TextField()
    anonima = models.BooleanField("anônima", default=True)
    nome = models.CharField(max_length=120, blank=True)
    contato = models.CharField(max_length=160, blank=True)
    status = models.CharField(max_length=12, choices=STATUS, default="recebida")
    resposta = models.TextField("resposta ao denunciante", blank=True,
                                help_text="Aparece para quem consultar o protocolo.")
    criado_em = models.DateTimeField("recebida em", auto_now_add=True)

    class Meta:
        verbose_name = "relato"
        verbose_name_plural = "🛡️ Canal de ética"
        ordering = ["-criado_em"]

    def __str__(self):
        return f"#{self.protocolo} — {self.get_categoria_display()}"
