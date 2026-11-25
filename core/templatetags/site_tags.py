import json
import re

from django import template
from django.templatetags.static import static
from django.utils.html import conditional_escape, format_html
from django.utils.safestring import mark_safe

register = template.Library()


@register.inclusion_tag("partials/avisos_secao.html", takes_context=True)
def avisos(context, local):
    """Renderiza os avisos em formato 'cartão' de um local: {% avisos "home-solucoes" %}"""
    return {"avisos": [a for a in context.get("AVISOS", []) if a.formato == "secao" and a.local == local]}


@register.filter
def destacar(titulo, trecho):
    """Envolve o trecho do título em <em> para receber a cor de destaque."""
    titulo = conditional_escape(titulo or "")
    if trecho:
        t = conditional_escape(trecho)
        titulo = titulo.replace(t, f"<em>{t}</em>", 1)
    return mark_safe(titulo)


@register.filter
def paragrafos(texto):
    partes = [p.strip() for p in re.split(r"\n\s*\n", texto or "") if p.strip()]
    return mark_safe("".join(
        format_html("<p>{}</p>", mark_safe(conditional_escape(p).replace("\n", "<br>"))) for p in partes))


@register.simple_tag
def icone(nome, classe="ico"):
    return mark_safe(f'<svg class="{classe}" aria-hidden="true"><use href="#i-{nome}"></use></svg>')


@register.filter
def split(texto, sep=","):
    return [p.strip() for p in (texto or "").split(sep) if p.strip()]


# ------------------------------------------------------------------ dados estruturados (schema.org)
def _jsonld(data):
    txt = json.dumps(data, ensure_ascii=False, indent=None).replace("<", "\\u003c")
    return mark_safe(f'<script type="application/ld+json">{txt}</script>')


def _abs(context, url):
    if not url:
        return ""
    return url if url.startswith("http") else context.get("BASE_URL", "") + url


def _logo(context):
    cfg = context["CFG"]
    return _abs(context, cfg.logo.url if cfg.logo else static("img/logo.png"))


@register.filter
def na_lista(pk, ids):
    """True se o produto já está na lista de cotação: {{ p.pk|na_lista:ids_lista }}"""
    return str(pk) in (ids or ())


@register.filter
def unidade(codigo):
    from ..models import Produto
    return dict(Produto.UNIDADES).get(codigo, codigo)


@register.simple_tag(takes_context=True)
def jsonld_organizacao(context):
    cfg = context["CFG"]
    data = {
        "@context": "https://schema.org",
        "@type": ["Organization", "WholesaleStore"],
        "@id": context.get("BASE_URL", "") + "/#organizacao",
        "name": cfg.nome,
        "legalName": cfg.razao_social,
        "url": context.get("BASE_URL", "") + "/",
        "logo": _logo(context),
        "image": _abs(context, static("img/og-opexor.png")),
        "description": cfg.meta_descricao,
        "slogan": cfg.slogan,
        "areaServed": cfg.area_atuacao,
        "address": {"@type": "PostalAddress", "streetAddress": ", ".join(cfg.endereco.split(",")[:3]).strip(),
                    "addressLocality": cfg.cidade, "addressRegion": cfg.uf, "postalCode": cfg.cep,
                    "addressCountry": "BR"},
        "knowsAbout": [s.titulo for s in context.get("MENU_LINHAS", [])],
    }
    if cfg.cnpj:
        data["taxID"] = cfg.cnpj
    if cfg.telefone:
        data["telephone"] = cfg.telefone
    if cfg.email:
        data["email"] = cfg.email
    if cfg.redes:
        data["sameAs"] = [u for _, u in cfg.redes]
    return _jsonld(data)


@register.simple_tag(takes_context=True)
def jsonld_faq(context, perguntas):
    perguntas = list(perguntas or [])
    if not perguntas:
        return ""
    return _jsonld({
        "@context": "https://schema.org", "@type": "FAQPage",
        "mainEntity": [{"@type": "Question", "name": p.pergunta,
                        "acceptedAnswer": {"@type": "Answer", "text": p.resposta}} for p in perguntas]})


@register.simple_tag(takes_context=True)
def jsonld_artigo(context, c):
    return _jsonld({
        "@context": "https://schema.org", "@type": "Article",
        "headline": c.titulo, "description": c.resumo,
        "datePublished": c.data.isoformat(), "dateModified": c.atualizado_em.isoformat(),
        "image": [_abs(context, c.capa.url if c.capa else static("img/og-opexor.png"))],
        "author": {"@type": "Organization", "name": context["CFG"].nome},
        "publisher": {"@type": "Organization", "name": context["CFG"].nome,
                      "logo": {"@type": "ImageObject", "url": _logo(context)}},
        "mainEntityOfPage": _abs(context, c.get_absolute_url()),
    })


@register.simple_tag(takes_context=True)
def jsonld_linha(context, s):
    return _jsonld({
        "@context": "https://schema.org", "@type": "Service",
        "name": s.titulo, "description": s.meta_descricao or s.resumo,
        "serviceType": s.titulo, "url": _abs(context, s.get_absolute_url()),
        "areaServed": context["CFG"].area_atuacao,
        "provider": {"@id": context.get("BASE_URL", "") + "/#organizacao"},
        "audience": {"@type": "BusinessAudience", "audienceType": "Empresas e órgãos públicos"},
    })


@register.simple_tag(takes_context=True)
def jsonld_produto(context, p):
    data = {
        "@context": "https://schema.org", "@type": "Product",
        "name": p.nome, "description": p.resumo, "category": p.linha.titulo,
        "url": _abs(context, p.get_absolute_url()),
        "image": [_abs(context, p.imagem.url if p.imagem else static("img/og-opexor.png"))],
    }
    if p.marca:
        data["brand"] = {"@type": "Brand", "name": p.marca}
    if p.codigo:
        data["sku"] = p.codigo
    return _jsonld(data)


@register.simple_tag(takes_context=True)
def jsonld_trilha(context, *pares):
    """{% jsonld_trilha "Catálogo" "/catalogo/" p.nome "" %} → BreadcrumbList"""
    itens = [("Início", "/")] + list(zip(pares[::2], pares[1::2]))
    return _jsonld({
        "@context": "https://schema.org", "@type": "BreadcrumbList",
        "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": str(n),
                             **({"item": _abs(context, u)} if u else {})} for i, (n, u) in enumerate(itens)]})
