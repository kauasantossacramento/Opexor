import csv
from datetime import timedelta

from django.contrib import admin
from django.db.models import Count
from django.http import HttpResponse
from django.utils import timezone
from django.utils.html import format_html

from . import models


def miniatura(campo, tamanho=56):
    def _thumb(*args):  # usado como método do ModelAdmin: (self, obj)
        img = getattr(args[-1], campo)
        if img:
            return format_html(
                '<img src="{}" style="height:{}px;width:{}px;object-fit:cover;border-radius:10px">',
                img.url, tamanho, tamanho)
        return "—"
    _thumb.short_description = "imagem"
    return _thumb


@admin.action(description="Ativar selecionados")
def ativar(modeladmin, request, queryset):
    queryset.update(ativo=True)


@admin.action(description="Desativar selecionados")
def desativar(modeladmin, request, queryset):
    queryset.update(ativo=False)


def _escrever_csv(nome, cabecalho, linhas):
    resp = HttpResponse(content_type="text/csv; charset=utf-8")
    resp["Content-Disposition"] = f'attachment; filename="{nome}.csv"'
    resp.write("﻿")  # acentos corretos no Excel
    w = csv.writer(resp, delimiter=";")
    w.writerow(cabecalho)
    w.writerows(linhas)
    return resp


def exportar_csv(campos, nome):
    @admin.action(description="Exportar selecionados (planilha CSV)")
    def _exportar(modeladmin, request, queryset):
        linhas = []
        for obj in queryset:
            linha = []
            for c in campos:
                v = getattr(obj, f"get_{c}_display", None)
                v = v() if v else getattr(obj, c)
                linha.append(v if v is not None else "")
            linhas.append(linha)
        return _escrever_csv(nome, campos, linhas)
    return _exportar


def selo(texto, cor):
    return format_html('<span style="display:inline-block;padding:2px 10px;border-radius:99px;font-size:12px;'
                       'font-weight:600;background:{}1f;color:{}">{}</span>', cor, cor, texto)


CORES_STATUS = {"nova": "#25b6d1", "novo": "#25b6d1", "analise": "#587abc", "enviada": "#003058",
                "aprovada": "#1f8a5b", "entregue": "#1f8a5b", "homologado": "#1f8a5b", "autorizado": "#1f8a5b",
                "perdida": "#808285", "arquivada": "#808285", "inativo": "#808285", "recusado": "#808285"}


# --------------------------------------------------------------------------- configuração e textos
@admin.register(models.ConfiguracaoSite)
class ConfiguracaoSiteAdmin(admin.ModelAdmin):
    fieldsets = (
        ("Empresa", {"fields": ("nome", "razao_social", "cnpj", "inscricao_estadual", "slogan", "area_atuacao")}),
        ("Logos", {"fields": ("logo", "logo_branca")}),
        ("Contato", {"fields": ("telefone", "whatsapp", "email", "email_compras_publicas", "email_recebimento",
                                "endereco", "cidade", "uf", "cep", "horario", "mapa_embed")}),
        ("Catálogo e compras públicas", {
            "fields": ("catalogo_ativo", "publico_home", "publico_menu_auto", "dias_alerta_certidao"),
            "description": "Defina o que aparece no site quando não houver sessões públicas nem atas abertas.",
        }),
        ("Redes sociais", {"fields": ("instagram", "linkedin", "facebook", "youtube")}),
        ("Google e privacidade", {"fields": ("meta_descricao", "google_verificacao", "aviso_cookies")}),
    )

    def has_add_permission(self, request):
        return not models.ConfiguracaoSite.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(models.Secao)
class SecaoAdmin(admin.ModelAdmin):
    list_display = ("nome", "pagina", "titulo", "ativo", "thumb")
    list_filter = ("pagina", "ativo")
    list_editable = ("ativo",)
    search_fields = ("nome", "titulo", "texto")
    thumb = miniatura("imagem", 40)
    fieldsets = (
        (None, {"fields": ("nome", "pagina", "chave", "ativo")}),
        ("Textos", {"fields": ("sobretitulo", "titulo", "destaque", "subtitulo", "texto", "itens")}),
        ("Imagem e botão", {"fields": ("imagem", "botao_texto", "botao_link")}),
    )

    def has_add_permission(self, request):
        return request.user.is_superuser

    def get_readonly_fields(self, request, obj=None):
        return () if obj is None else ("chave",)


@admin.register(models.Aviso)
class AvisoAdmin(admin.ModelAdmin):
    list_display = ("titulo", "tipo", "formato", "local", "inicio", "fim", "ativo", "ordem")
    list_filter = ("formato", "tipo", "local", "ativo")
    list_editable = ("ativo", "ordem")
    search_fields = ("titulo", "texto")
    autocomplete_fields = ("licitacao", "produto", "demanda")
    actions = (ativar, desativar)
    fieldsets = (
        ("Conteúdo", {"fields": ("tipo", "titulo", "texto", "imagem")}),
        ("Onde e como aparece", {
            "fields": ("formato", "local", "frequencia", "ativo", "ordem"),
            "description": "Cartão em seção: aparece no local escolhido. Modal: abre uma janela ao "
                           "entrar na página. Faixa: barra fina no topo do site.",
        }),
        ("Botão / anexo", {"fields": ("licitacao", "produto", "demanda", "botao_texto", "botao_link", "anexo")}),
        ("Período", {"fields": ("inicio", "fim")}),
    )


# --------------------------------------------------------------------------- cotações
class ItemCotacaoInline(admin.TabularInline):
    model = models.ItemCotacao
    extra = 0
    fields = ("descricao", "quantidade", "unidade", "produto")
    autocomplete_fields = ("produto",)


@admin.action(description="Exportar itens das cotações selecionadas (CSV)")
def exportar_itens(modeladmin, request, queryset):
    linhas = []
    for c in queryset.prefetch_related("itens__produto"):
        for i in c.itens.all():
            linhas.append([c.protocolo, c.organizacao, c.cnpj, c.cidade, c.uf, i.descricao,
                           i.produto.codigo if i.produto else "", i.quantidade, i.unidade])
        for livre in models.linhas_de(c.itens_livres):
            linhas.append([c.protocolo, c.organizacao, c.cnpj, c.cidade, c.uf, livre, "", "", ""])
    return _escrever_csv("itens-cotacoes", ["protocolo", "cliente", "cnpj", "cidade", "uf", "item", "codigo",
                                            "quantidade", "unidade"], linhas)


@admin.register(models.Cotacao)
class CotacaoAdmin(admin.ModelAdmin):
    list_display = ("protocolo", "organizacao", "tipo", "cidade", "uf", "n_itens", "modalidade", "prazo",
                    "status_selo", "status", "criado_em")
    list_display_links = ("protocolo", "organizacao")
    list_filter = ("status", "tipo", "modalidade", "prazo", "uf", "criado_em")
    list_editable = ("status",)
    search_fields = ("protocolo", "organizacao", "cnpj", "responsavel", "email", "cidade", "itens_livres",
                     "itens__descricao")
    readonly_fields = ("protocolo", "organizacao", "cnpj", "tipo", "cidade", "uf", "linhas_txt", "itens_livres",
                       "modalidade", "prazo", "responsavel", "cargo", "email", "telefone", "mensagem", "criado_em",
                       "atualizado_em")
    fieldsets = (
        ("Cliente", {"fields": ("protocolo", "organizacao", "cnpj", "tipo", "cidade", "uf")}),
        ("Pedido", {"fields": ("linhas_txt", "itens_livres", "modalidade", "prazo", "mensagem")}),
        ("Contato", {"fields": ("responsavel", "cargo", "email", "telefone", "criado_em", "atualizado_em")}),
        ("Atendimento", {"fields": ("status", "valor_estimado", "resposta", "observacoes"),
                         "description": "A “mensagem ao cliente” aparece quando ele acompanha a cotação "
                                        "pelo protocolo no site."}),
    )
    inlines = (ItemCotacaoInline,)
    date_hierarchy = "criado_em"
    actions = (exportar_csv(["protocolo", "organizacao", "cnpj", "tipo", "cidade", "uf", "modalidade", "prazo",
                             "responsavel", "cargo", "email", "telefone", "status", "valor_estimado", "criado_em"],
                            "cotacoes"), exportar_itens)

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(_n=Count("itens"))

    @admin.display(description="itens", ordering="_n")
    def n_itens(self, obj):
        return obj._n + len(models.linhas_de(obj.itens_livres))

    @admin.display(description="situação")
    def status_selo(self, obj):
        return selo(obj.get_status_display(), CORES_STATUS.get(obj.status, "#587abc"))

    @admin.display(description="linhas de interesse")
    def linhas_txt(self, obj):
        return ", ".join(s.titulo for s in obj.linhas.all()) or "—"

    def has_add_permission(self, request):
        return False


# --------------------------------------------------------------------------- catálogo
class ProdutoInline(admin.TabularInline):
    model = models.Produto
    extra = 0
    fields = ("nome", "marca", "unidade", "destaque", "ativo", "ordem")
    show_change_link = True


@admin.register(models.Linha)
class LinhaAdmin(admin.ModelAdmin):
    list_display = ("titulo", "tipo", "icone", "total_produtos", "ativo", "ordem")
    list_editable = ("ativo", "ordem")
    list_filter = ("tipo", "ativo")
    search_fields = ("titulo", "resumo")
    prepopulated_fields = {"slug": ("titulo",)}
    inlines = (ProdutoInline,)
    fieldsets = (
        (None, {"fields": ("titulo", "slug", "tipo", "icone", "resumo", "ativo", "ordem")}),
        ("Página da linha", {"fields": ("descricao", "entregas", "publico", "cnae", "imagem", "meta_descricao")}),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(_n=Count("produtos"))

    @admin.display(description="produtos", ordering="_n")
    def total_produtos(self, obj):
        return obj._n


@admin.register(models.Produto)
class ProdutoAdmin(admin.ModelAdmin):
    list_display = ("thumb", "nome", "linha", "marca", "codigo", "unidade", "vezes_cotado", "destaque", "ativo",
                    "ordem")
    list_display_links = ("thumb", "nome")
    list_filter = ("linha", "destaque", "ativo", "unidade")
    list_editable = ("destaque", "ativo", "ordem")
    search_fields = ("nome", "codigo", "marca", "resumo", "palavras_chave")
    prepopulated_fields = {"slug": ("nome",)}
    list_select_related = ("linha",)
    actions = (ativar, desativar)
    thumb = miniatura("imagem", 44)
    fieldsets = (
        ("Produto", {"fields": ("linha", "nome", "slug", "marca", "codigo", "unidade", "resumo", "imagem")}),
        ("Detalhes", {"fields": ("descricao", "especificacoes", "palavras_chave")}),
        ("Publicação", {"fields": ("destaque", "ativo", "ordem")}),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(_c=Count("cotacoes"))

    @admin.display(description="cotado", ordering="_c")
    def vezes_cotado(self, obj):
        return obj._c


# --------------------------------------------------------------------------- compras públicas
class AdesaoInline(admin.TabularInline):
    model = models.PedidoAdesao
    extra = 0
    fields = ("orgao", "cnpj", "responsavel", "telefone", "status", "criado_em")
    readonly_fields = ("orgao", "cnpj", "responsavel", "telefone", "criado_em")
    can_delete = False


@admin.register(models.Licitacao)
class LicitacaoAdmin(admin.ModelAdmin):
    list_display = ("titulo", "orgao", "modalidade", "numero", "inicio", "situacao", "ata", "destaque",
                    "publicado")
    list_filter = ("situacao", "modalidade", "aceita_adesao", "publicado", "uf")
    list_editable = ("situacao", "destaque", "publicado")
    search_fields = ("titulo", "orgao", "numero", "resumo", "objeto", "cidade")
    prepopulated_fields = {"slug": ("titulo",)}
    filter_horizontal = ("linhas",)
    date_hierarchy = "inicio"
    inlines = (AdesaoInline,)
    fieldsets = (
        ("Processo", {"fields": ("titulo", "slug", "orgao", "modalidade", "numero", "resumo", "objeto", "linhas")}),
        ("Sessão", {"fields": ("inicio", "cidade", "uf", "portal", "link_edital", "situacao")}),
        ("Ata de registro de preços", {"fields": ("aceita_adesao", "vigencia_ata"),
                                       "description": "Com a ata homologada e vigente, órgãos podem pedir "
                                                      "adesão (carona) direto pela página."}),
        ("Publicação", {"fields": ("destaque", "publicado")}),
    )

    @admin.display(description="ata", boolean=True)
    def ata(self, obj):
        return obj.ata_aberta


@admin.register(models.PedidoAdesao)
class PedidoAdesaoAdmin(admin.ModelAdmin):
    list_display = ("orgao", "licitacao", "cidade", "uf", "responsavel", "telefone", "status", "criado_em")
    list_filter = ("status", "licitacao", "uf")
    list_editable = ("status",)
    search_fields = ("orgao", "cnpj", "responsavel", "email")
    readonly_fields = ("licitacao", "orgao", "cnpj", "cidade", "uf", "responsavel", "cargo", "email", "telefone",
                       "itens", "criado_em")
    fields = readonly_fields + ("status", "observacoes")
    actions = (exportar_csv(["orgao", "cnpj", "cidade", "uf", "responsavel", "cargo", "email", "telefone", "itens",
                             "status", "criado_em"], "adesoes"),)

    def has_add_permission(self, request):
        return False


# --------------------------------------------------------------------------- fornecedores
@admin.register(models.Demanda)
class DemandaAdmin(admin.ModelAdmin):
    list_display = ("titulo", "linha", "tipo", "abrangencia", "prazo", "destaque", "ativo", "total_cadastros")
    list_filter = ("ativo", "tipo", "linha")
    list_editable = ("destaque", "ativo")
    search_fields = ("titulo", "resumo")
    prepopulated_fields = {"slug": ("titulo",)}
    actions = (ativar, desativar)
    fieldsets = (
        ("Demanda", {"fields": ("titulo", "slug", "linha", "tipo", "resumo")}),
        ("Condições", {"fields": ("abrangencia", "volume", "descricao", "requisitos")}),
        ("Publicação", {"fields": ("prazo", "destaque", "ativo", "ordem")}),
    )

    @admin.display(description="cadastros")
    def total_cadastros(self, obj):
        return obj.cadastros.count()


@admin.register(models.CadastroFornecedor)
class CadastroFornecedorAdmin(admin.ModelAdmin):
    list_display = ("razao_social", "cnpj", "tipo", "cidade", "uf", "contato", "telefone", "status", "criado_em",
                    "arquivo")
    list_filter = ("status", "tipo", "uf", "linhas", "demanda", "criado_em")
    list_editable = ("status",)
    search_fields = ("razao_social", "cnpj", "marcas", "contato", "email", "cidade")
    readonly_fields = ("demanda", "razao_social", "cnpj", "tipo", "linhas_txt", "marcas", "cidade", "uf", "contato",
                       "email", "telefone", "site", "catalogo", "mensagem", "criado_em")
    fields = readonly_fields + ("status", "observacoes")
    date_hierarchy = "criado_em"
    actions = (exportar_csv(["razao_social", "cnpj", "tipo", "marcas", "cidade", "uf", "contato", "email", "telefone",
                             "site", "status", "criado_em"], "fornecedores"),)

    @admin.display(description="linhas que atende")
    def linhas_txt(self, obj):
        return ", ".join(x.titulo for x in obj.linhas.all()) or "—"

    @admin.display(description="catálogo")
    def arquivo(self, obj):
        return format_html('<a href="{}" target="_blank">baixar</a>', obj.catalogo.url) if obj.catalogo else "—"

    def has_add_permission(self, request):
        return False


# --------------------------------------------------------------------------- conteúdo e documentos
@admin.register(models.Conteudo)
class ConteudoAdmin(admin.ModelAdmin):
    list_display = ("thumb", "titulo", "categoria", "data", "publicado")
    list_display_links = ("thumb", "titulo")
    list_filter = ("publicado", "categoria")
    list_editable = ("publicado",)
    search_fields = ("titulo", "resumo", "corpo")
    prepopulated_fields = {"slug": ("titulo",)}
    date_hierarchy = "data"
    thumb = miniatura("capa")


@admin.register(models.Pergunta)
class PerguntaAdmin(admin.ModelAdmin):
    list_display = ("pergunta", "local", "ativo", "ordem")
    list_filter = ("local", "ativo")
    list_editable = ("ativo", "ordem")
    search_fields = ("pergunta", "resposta")


@admin.register(models.ImagemGaleria)
class ImagemGaleriaAdmin(admin.ModelAdmin):
    list_display = ("thumb", "titulo", "ativo", "ordem")
    list_editable = ("ativo", "ordem")
    thumb = miniatura("imagem")


@admin.register(models.Documento)
class DocumentoAdmin(admin.ModelAdmin):
    list_display = ("titulo", "categoria", "emissao", "validade", "situacao", "ativo", "ordem")
    list_filter = ("categoria", "ativo")
    list_editable = ("ativo", "ordem")
    search_fields = ("titulo",)

    @admin.display(description="situação", ordering="validade")
    def situacao(self, obj):
        if obj.validade is None:
            return selo("sem validade", "#808285")
        dias = obj.dias_restantes
        if dias < 0:
            return selo(f"vencida há {-dias} dia(s)", "#b42318")
        limite = models.ConfiguracaoSite.carregar().dias_alerta_certidao
        if dias <= limite:
            return selo(f"vence em {dias} dia(s)", "#b54708")
        return selo(f"válida até {obj.validade:%d/%m/%Y}", "#1f8a5b")


# --------------------------------------------------------------------------- formulários recebidos
@admin.register(models.MensagemContato)
class MensagemContatoAdmin(admin.ModelAdmin):
    list_display = ("nome", "email", "telefone", "assunto", "criado_em", "lida")
    list_filter = ("lida", "criado_em")
    list_editable = ("lida",)
    search_fields = ("nome", "email", "mensagem")
    readonly_fields = ("nome", "email", "telefone", "assunto", "mensagem", "criado_em")
    date_hierarchy = "criado_em"

    def has_add_permission(self, request):
        return False


@admin.register(models.Denuncia)
class DenunciaAdmin(admin.ModelAdmin):
    list_display = ("protocolo", "categoria", "anonima", "status", "criado_em")
    list_filter = ("status", "categoria", "anonima")
    list_editable = ("status",)
    search_fields = ("protocolo", "relato")
    readonly_fields = ("protocolo", "categoria", "relato", "anonima", "nome", "contato", "criado_em")
    fields = readonly_fields + ("status", "resposta")

    def has_add_permission(self, request):
        return False


def resumo_painel():
    """Números e alertas da página inicial do painel."""
    hoje = timezone.localdate()
    agora = timezone.now()
    cfg = models.ConfiguracaoSite.carregar()
    inicio_mes = hoje.replace(day=1)
    cot = models.Cotacao.objects
    return {
        "kpis": [
            ("Cotações novas", cot.filter(status="nova").count(), "core/cotacao/?status__exact=nova",
             "fas fa-inbox", "#25b6d1"),
            ("Em análise", cot.filter(status="analise").count(), "core/cotacao/?status__exact=analise",
             "fas fa-hourglass-half", "#587abc"),
            ("Aprovadas no mês", cot.filter(status__in=("aprovada", "entregue"),
                                            atualizado_em__date__gte=inicio_mes).count(),
             "core/cotacao/?status__exact=aprovada", "fas fa-check-circle", "#1f8a5b"),
            ("Fornecedores novos", models.CadastroFornecedor.objects.filter(status="novo").count(),
             "core/cadastrofornecedor/?status__exact=novo", "fas fa-truck-loading", "#003058"),
            ("Pedidos de adesão", models.PedidoAdesao.objects.filter(status="novo").count(),
             "core/pedidoadesao/?status__exact=novo", "fas fa-file-signature", "#003058"),
            ("Mensagens não lidas", models.MensagemContato.objects.filter(lida=False).count(),
             "core/mensagemcontato/?lida__exact=0", "fas fa-envelope", "#587abc"),
        ],
        "certidoes": models.Documento.vencendo(cfg.dias_alerta_certidao)[:8],
        "sessoes": models.Licitacao.objects.filter(situacao__in=("prevista", "disputa"), inicio__gte=agora,
                                                   inicio__lte=agora + timedelta(days=10))
                                           .order_by("inicio")[:6],
        "ultimas": cot.all()[:6],
        "mais_cotados": (models.Produto.objects.annotate(n=Count("cotacoes")).filter(n__gt=0)
                         .order_by("-n", "nome")[:6]),
        "etica_aberta": models.Denuncia.objects.exclude(status="concluida").count(),
        "hoje": hoje,
    }
