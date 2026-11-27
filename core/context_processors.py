from django.conf import settings
from django.urls import Resolver404, resolve

from .models import Aviso, ConfiguracaoSite, Secao, Solucao

# Nome da rota → "local" usado nos avisos e no menu
PAGINA_POR_ROTA = {
    "home": "home",
    "sobre": "sobre",
    "solucoes": "solucoes",
    "solucao": "solucoes",
    "setor_publico": "setor-publico",
    "cotacao": "cotacao",
    "cotacao_enviada": "cotacao",
    "cotacao_acompanhar": "cotacao",
    "fornecedores": "fornecedores",
    "carreiras": "carreiras",
    "vaga": "carreiras",
    "noticias": "noticias",
    "noticia": "noticias",
    "contato": "contato",
    "etica": "etica",
    "privacidade": "privacidade",
}


class Secoes(dict):
    """Permite usar {{ S.chave.titulo }} sem quebrar se a seção não existir."""

    def __missing__(self, key):
        return Secao(chave=key, ativo=False)


def site(request):
    if request.path.startswith("/painel"):
        return {}
    try:
        nome_rota = resolve(request.path_info).url_name
    except Resolver404:
        nome_rota = ""
    pagina = PAGINA_POR_ROTA.get(nome_rota, "")

    avisos = list(Aviso.vigentes())
    globais = [a for a in avisos if a.local in ("todas", pagina)]
    base = settings.SITE_URL or f"{request.scheme}://{request.get_host()}"
    return {
        "CFG": ConfiguracaoSite.carregar(),
        "S": Secoes({s.chave: s for s in Secao.objects.all()}),
        "PAGINA": pagina,
        "BASE_URL": base,
        "CANONICAL": base + request.path,
        "AVISOS": avisos,
        "AVISOS_MODAL": [a for a in globais if a.formato == "modal"],
        "AVISOS_FAIXA": [a for a in globais if a.formato == "faixa"],
        "MENU_SOLUCOES": Solucao.objects.filter(ativo=True).only("titulo", "slug", "icone", "resumo"),
    }
