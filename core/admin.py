import csv

from django.contrib import admin
from django.http import HttpResponse
from django.utils import timezone
from django.utils.html import format_html

from . import models


def miniatura(campo, tamanho=60):
    def _thumb(*args):  # usado como método do ModelAdmin: (self, obj)
        img = getattr(args[-1], campo)
        if img:
            return format_html(
                '<img src="{}" style="height:{}px;width:{}px;object-fit:cover;border-radius:8px">',
                img.url, tamanho, int(tamanho * 1.4))
        return "—"
    _thumb.short_description = "imagem"
    return _thumb


def link_arquivo(campo, rotulo="baixar"):
    def _link(*args):
        f = getattr(args[-1], campo)
        return format_html('<a href="{}">{}</a>', f.url, rotulo) if f else "—"
    _link.short_description = campo
    return _link


def exportar_csv(campos, nome):
    """Ação 'Exportar para planilha (CSV)' — abre direto no Excel/LibreOffice."""
    @admin.action(description="Exportar selecionados para planilha (CSV)")
    def _acao(modeladmin, request, queryset):
        resp = HttpResponse(content_type="text/csv; charset=utf-8")
        resp["Content-Disposition"] = f'attachment; filename="{nome}-{timezone.localdate():%Y%m%d}.csv"'
        resp.write("﻿")  # BOM: acentos corretos no Excel
        w = csv.writer(resp, delimiter=";")
        w.writerow([rotulo for rotulo, _ in campos])
        for obj in queryset:
            w.writerow([fn(obj) for _, fn in campos])
        return resp
    return _acao


@admin.action(description="Ativar selecionados")
def ativar(modeladmin, request, queryset):
    queryset.update(ativo=True)


@admin.action(description="Desativar selecionados")
def desativar(modeladmin, request, queryset):
    queryset.update(ativo=False)


# --------------------------------------------------------------------------- site
@admin.register(models.ConfiguracaoSite)
class ConfiguracaoSiteAdmin(admin.ModelAdmin):
    fieldsets = (
        ("Empresa", {"fields": ("nome", "razao_social", "cnpj", "slogan")}),
        ("Logos", {"fields": ("logo", "logo_branca"),
                   "description": "Vazio = logos oficiais do manual da marca (recomendado)."}),
        ("Contato", {"fields": ("telefone", "whatsapp", "email", "email_recebimento", "horario",
                                "prazo_resposta")}),
        ("Endereço", {"fields": ("logradouro", "bairro", "cidade", "uf", "cep", "mapa_embed")}),
        ("Redes sociais", {"fields": ("instagram", "linkedin", "facebook", "youtube")}),
        ("Google / SEO", {"fields": ("meta_descricao", "palavras_chave", "codigo_analytics",
                                     "verificacao_google")}),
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
        # Seções são criadas pelo sistema (cada uma corresponde a um bloco do layout).
        return request.user.is_superuser

    def get_readonly_fields(self, request, obj=None):
        return () if obj is None else ("chave",)


@admin.register(models.Aviso)
class AvisoAdmin(admin.ModelAdmin):
    list_display = ("titulo", "tipo", "formato", "local", "inicio", "fim", "ativo", "ordem")
    list_filter = ("formato", "tipo", "local", "ativo")
    list_editable = ("ativo", "ordem")
    search_fields = ("titulo", "texto")
    autocomplete_fields = ("vaga",)
    actions = (ativar, desativar)
    fieldsets = (
        ("Conteúdo", {"fields": ("tipo", "titulo", "texto", "imagem")}),
        ("Onde e como aparece", {
            "fields": ("formato", "local", "frequencia", "ativo", "ordem"),
            "description": "Cartão em seção: aparece no local escolhido. Modal: abre uma janela ao "
                           "entrar na página. Faixa: barra fina no topo do site.",
        }),
        ("Botão / anexo", {"fields": ("vaga", "botao_texto", "botao_link", "anexo")}),
        ("Período", {"fields": ("inicio", "fim")}),
    )


# --------------------------------------------------------------------------- comercial
class ItemCotacaoInline(admin.TabularInline):
    model = models.ItemCotacao
    extra = 0
    fields = ("descricao", "quantidade", "unidade", "solucao")


@admin.register(models.Cotacao)
class CotacaoAdmin(admin.ModelAdmin):
    list_display = ("protocolo", "cliente", "tipo_cliente", "total_itens", "cidade_uf", "prazo_desejado",
                    "status", "criado_em")
    list_filter = ("status", "tipo_cliente", "uf", "criado_em")
    list_editable = ("status",)
    search_fields = ("protocolo", "organizacao", "nome", "email", "cnpj", "itens__descricao", "processo")
    date_hierarchy = "criado_em"
    inlines = (ItemCotacaoInline,)
    readonly_fields = ("protocolo", "criado_em", "atualizado_em", "anexo_link")
    fieldsets = (
        ("Cliente", {"fields": ("protocolo", "tipo_cliente", "organizacao", "cnpj", "nome", "email",
                                "telefone", "cidade", "uf")}),
        ("Pedido", {"fields": ("prazo_desejado", "processo", "observacoes", "anexo", "anexo_link")}),
        ("Atendimento", {"fields": ("status", "resposta", "valor_proposta", "notas_internas",
                                    "criado_em", "atualizado_em"),
                         "description": "A “mensagem ao cliente” aparece na página de acompanhamento."}),
    )
    anexo_link = link_arquivo("anexo", "baixar anexo")
    actions = (exportar_csv([
        ("Protocolo", lambda c: c.protocolo),
        ("Data", lambda c: timezone.localtime(c.criado_em).strftime("%d/%m/%Y %H:%M")),
        ("Status", lambda c: c.get_status_display()),
        ("Tipo", lambda c: c.get_tipo_cliente_display()),
        ("Empresa/Órgão", lambda c: c.organizacao),
        ("CNPJ", lambda c: c.cnpj),
        ("Responsável", lambda c: c.nome),
        ("E-mail", lambda c: c.email),
        ("Telefone", lambda c: c.telefone),
        ("Cidade/UF", lambda c: f"{c.cidade}/{c.uf}"),
        ("Itens", lambda c: " | ".join(str(i) for i in c.itens.all())),
        ("Valor proposta", lambda c: c.valor_proposta or ""),
    ], "cotacoes"),)

    @admin.display(description="cliente", ordering="organizacao")
    def cliente(self, obj):
        return obj.organizacao or obj.nome

    @admin.display(description="itens")
    def total_itens(self, obj):
        return obj.itens.count()

    @admin.display(description="cidade")
    def cidade_uf(self, obj):
        return f"{obj.cidade}/{obj.uf}" if obj.cidade else "—"


@admin.register(models.Fornecedor)
class FornecedorAdmin(admin.ModelAdmin):
    list_display = ("razao_social", "cnpj", "tipo", "contato", "telefone", "cidade", "uf", "status", "criado_em")
    list_filter = ("status", "tipo", "uf", "linhas")
    list_editable = ("status",)
    search_fields = ("razao_social", "cnpj", "contato", "email", "cidade", "mensagem")
    filter_horizontal = ("linhas",)
    readonly_fields = ("criado_em", "catalogo_link")
    fieldsets = (
        ("Empresa", {"fields": ("razao_social", "cnpj", "tipo", "cidade", "uf", "site")}),
        ("Contato", {"fields": ("contato", "cargo", "email", "telefone")}),
        ("Fornecimento", {"fields": ("linhas", "mensagem", "catalogo", "catalogo_link")}),
        ("Homologação", {"fields": ("status", "observacoes", "criado_em")}),
    )
    catalogo_link = link_arquivo("catalogo", "baixar catálogo")
    actions = (exportar_csv([
        ("Razão social", lambda f: f.razao_social), ("CNPJ", lambda f: f.cnpj),
        ("Perfil", lambda f: f.get_tipo_display()), ("Contato", lambda f: f.contato),
        ("E-mail", lambda f: f.email), ("Telefone", lambda f: f.telefone),
        ("Cidade/UF", lambda f: f"{f.cidade}/{f.uf}"),
        ("Linhas", lambda f: ", ".join(str(x) for x in f.linhas.all())),
        ("Status", lambda f: f.get_status_display()),
    ], "fornecedores"),)


@admin.register(models.MensagemContato)
class MensagemContatoAdmin(admin.ModelAdmin):
    list_display = ("nome", "empresa", "assunto", "email", "telefone", "criado_em", "lida")
    list_filter = ("lida", "assunto", "criado_em")
    list_editable = ("lida",)
    search_fields = ("nome", "email", "empresa", "mensagem")
    readonly_fields = ("nome", "email", "telefone", "empresa", "assunto", "mensagem", "criado_em")
    date_hierarchy = "criado_em"

    def has_add_permission(self, request):
        return False


# --------------------------------------------------------------------------- conteúdo
@admin.register(models.Solucao)
class SolucaoAdmin(admin.ModelAdmin):
    list_display = ("titulo", "icone", "servico", "destaque", "ativo", "ordem")
    list_editable = ("destaque", "ativo", "ordem")
    list_filter = ("servico", "ativo")
    search_fields = ("titulo", "resumo", "itens")
    prepopulated_fields = {"slug": ("titulo",)}
    actions = (ativar, desativar)
    fieldsets = (
        (None, {"fields": ("titulo", "slug", "icone", "resumo", "servico", "destaque", "ativo", "ordem")}),
        ("Página da solução", {"fields": ("descricao", "itens", "aplicacoes", "cnae", "imagem")}),
    )


@admin.register(models.Etapa)
class EtapaAdmin(admin.ModelAdmin):
    list_display = ("titulo", "resumo", "ativo", "ordem")
    list_editable = ("ativo", "ordem")


@admin.register(models.Diferencial)
class DiferencialAdmin(admin.ModelAdmin):
    list_display = ("titulo", "icone", "ativo", "ordem")
    list_editable = ("ativo", "ordem")


@admin.register(models.Segmento)
class SegmentoAdmin(admin.ModelAdmin):
    list_display = ("titulo", "icone", "ativo", "ordem")
    list_editable = ("ativo", "ordem")


@admin.register(models.Numero)
class NumeroAdmin(admin.ModelAdmin):
    list_display = ("__str__", "ativo", "ordem")
    list_editable = ("ativo", "ordem")


@admin.register(models.Documento)
class DocumentoAdmin(admin.ModelAdmin):
    list_display = ("titulo", "categoria", "validade", "situacao_badge", "publico", "ativo", "ordem")
    list_filter = ("categoria", "ativo", "publico")
    list_editable = ("ativo", "ordem")
    search_fields = ("titulo", "descricao")

    @admin.display(description="situação", ordering="validade")
    def situacao_badge(self, obj):
        cores = {"valido": ("success", "Válido"), "vencendo": ("warning", "Vence em breve"),
                 "vencido": ("danger", "Vencido"), "sem-validade": ("secondary", "—")}
        cor, txt = cores[obj.situacao]
        return format_html('<span class="badge text-bg-{}">{}</span>', cor, txt)


@admin.register(models.Noticia)
class NoticiaAdmin(admin.ModelAdmin):
    list_display = ("thumb", "titulo", "categoria", "data", "publicado")
    list_display_links = ("thumb", "titulo")
    list_filter = ("publicado", "categoria")
    list_editable = ("publicado",)
    search_fields = ("titulo", "resumo", "conteudo")
    prepopulated_fields = {"slug": ("titulo",)}
    date_hierarchy = "data"
    thumb = miniatura("capa")


# --------------------------------------------------------------------------- pessoas
class CandidaturaInline(admin.TabularInline):
    model = models.Candidatura
    extra = 0
    fields = ("nome", "telefone", "email", "status", "criado_em")
    readonly_fields = ("nome", "telefone", "email", "criado_em")
    show_change_link = True
    can_delete = False


@admin.register(models.Vaga)
class VagaAdmin(admin.ModelAdmin):
    list_display = ("titulo", "area", "local", "regime", "quantidade", "prazo", "ativo", "total_candidaturas")
    list_filter = ("ativo", "regime", "modalidade", "area")
    list_editable = ("ativo",)
    search_fields = ("titulo", "resumo", "descricao")
    prepopulated_fields = {"slug": ("titulo",)}
    actions = (ativar, desativar)
    inlines = (CandidaturaInline,)
    fieldsets = (
        ("Vaga", {"fields": ("titulo", "slug", "area", "resumo", "regime", "modalidade", "quantidade", "salario")}),
        ("Local", {"fields": ("local",)}),
        ("Detalhes", {"fields": ("descricao", "requisitos")}),
        ("Publicação", {"fields": ("prazo", "ativo", "ordem")}),
    )

    @admin.display(description="candidaturas")
    def total_candidaturas(self, obj):
        return obj.candidaturas.count()


@admin.register(models.Candidatura)
class CandidaturaAdmin(admin.ModelAdmin):
    list_display = ("nome", "vaga", "telefone", "email", "cidade", "status", "criado_em", "cv")
    list_filter = ("status", "vaga", "criado_em")
    list_editable = ("status",)
    search_fields = ("nome", "email", "telefone", "cidade")
    readonly_fields = ("vaga", "nome", "email", "telefone", "cidade", "linkedin", "cv", "mensagem", "criado_em")
    fields = readonly_fields + ("status", "observacoes")
    date_hierarchy = "criado_em"
    cv = link_arquivo("curriculo", "baixar currículo")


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
