import json
import re

from django import template
from django.utils.html import conditional_escape, format_html, format_html_join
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


@register.filter
def artigo(texto):
    """Texto simples → HTML: '## ' vira <h2>, linhas com '- ' viram lista, o resto parágrafos."""
    html = []
    for bloco in re.split(r"\n\s*\n", texto or ""):
        linhas = [l.strip() for l in bloco.strip().splitlines() if l.strip()]
        if not linhas:
            continue
        if all(l.startswith(("- ", "• ")) for l in linhas):
            html.append(format_html("<ul>{}</ul>", format_html_join("", "<li>{}</li>", ((l[2:],) for l in linhas))))
        elif len(linhas) == 1 and linhas[0].startswith("## "):
            html.append(format_html("<h2>{}</h2>", linhas[0][3:]))
        else:
            html.append(format_html("<p>{}</p>", mark_safe("<br>".join(conditional_escape(l) for l in linhas))))
    return mark_safe("".join(html))


@register.simple_tag
def icone(nome, classe="ico"):
    nome = re.sub(r"[^a-z0-9-]", "", str(nome))
    return mark_safe(f'<svg class="{classe}" aria-hidden="true"><use href="#i-{nome}"></use></svg>')


@register.filter
def jsonld(dados):
    """Serializa um dict como JSON-LD seguro para <script type="application/ld+json">."""
    txt = json.dumps(dados, ensure_ascii=False, default=str)
    return mark_safe(txt.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026"))


@register.simple_tag(takes_context=True)
def schema_org(context):
    """Dados estruturados da empresa (Organization + LocalBusiness) para o Google."""
    cfg, base = context["CFG"], context["BASE_URL"]
    redes = [u for u in (cfg.instagram, cfg.linkedin, cfg.facebook, cfg.youtube) if u]
    dados = {
        "@context": "https://schema.org",
        "@type": ["Organization", "LocalBusiness"],
        "@id": f"{base}/#empresa",
        "name": cfg.nome,
        "legalName": cfg.razao_social,
        "taxID": cfg.cnpj,
        "url": base + "/",
        "logo": f"{base}/static/img/og-opexor.png",
        "image": f"{base}/static/img/og-opexor.png",
        "description": cfg.meta_descricao,
        "slogan": cfg.slogan,
        "email": cfg.email,
        "telephone": cfg.telefone,
        "foundingDate": "2025-10-10",
        "address": {
            "@type": "PostalAddress",
            "streetAddress": cfg.logradouro,
            "addressLocality": cfg.cidade,
            "addressRegion": cfg.uf,
            "postalCode": cfg.cep,
            "addressCountry": "BR",
        },
        "areaServed": {"@type": "Country", "name": "Brasil"},
        "knowsAbout": [s.titulo for s in context.get("MENU_SOLUCOES", [])],
    }
    if redes:
        dados["sameAs"] = redes
    return mark_safe(f'<script type="application/ld+json">{jsonld(dados)}</script>')


@register.simple_tag(takes_context=True)
def breadcrumbs(context, *pares):
    """{% breadcrumbs "Soluções" "/solucoes/" "Informática" "" %} → trilha visível + JSON-LD."""
    base = context["BASE_URL"]
    itens = [("Início", "/")] + [(pares[i], pares[i + 1]) for i in range(0, len(pares) - 1, 2)]
    lista = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": n, "name": nome, **({"item": base + url} if url else {})}
            for n, (nome, url) in enumerate(itens, 1)
        ],
    }
    partes = []
    for n, (nome, url) in enumerate(itens):
        if url and n < len(itens) - 1:
            partes.append(format_html('<a href="{}">{}</a>', url, nome))
        else:
            partes.append(format_html('<span aria-current="page">{}</span>', nome))
    trilha = mark_safe('<span class="crumbs__sep" aria-hidden="true">/</span>'.join(partes))
    return format_html('<nav class="crumbs" aria-label="Você está em">{}</nav>'
                       '<script type="application/ld+json">{}</script>', trilha, jsonld(lista))


@register.filter
def dividir(item):
    """'Título | texto' → ("Título", "texto"). Usado nas listas editáveis com descrição."""
    titulo, _, texto = str(item).partition(" | ")
    return titulo.strip(), texto.strip()
