from django import template

register = template.Library()


@register.inclusion_tag("admin/_resumo.html", takes_context=True)
def painel_resumo(context):
    from ..admin import resumo_painel
    dados = resumo_painel()
    dados["request"] = context.get("request")
    return dados
