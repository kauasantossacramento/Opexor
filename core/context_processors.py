from django.conf import settings
from django.urls import Resolver404, resolve

from .lista import ListaCotacao
from .models import Aviso, ConfiguracaoSite, Licitacao, Linha, Secao

# Nome da rota → "local" usado nos avisos e no menu
PAGINA_POR_ROTA = {
    "home": "home",
    "sobre": "sobre",
    "linhas": "solucoes", "linha": "solucoes",
    "catalogo": "catalogo", "produto": "catalogo",
    "cotacao": "cotacao", "acompanhar": "cotacao",
    "publico": "publico", "licitacao": "publico",
    "fornecedores": "fornecedores", "demanda": "fornecedores",
    "conteudos": "conteudos", "conteudo": "conteudos",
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
    base = settings.SITE_URL or f"{request.scheme}://{request.get_host()}"

    cfg = ConfiguracaoSite.carregar()
    lista = ListaCotacao(request)
    tem_publico = Licitacao.proximas().exists() or Licitacao.atas_abertas().exists()
    avisos = list(Aviso.vigentes())
    globais = [a for a in avisos if a.local in ("todas", pagina)]
    return {
        "CFG": cfg,
        "TEM_PUBLICO": tem_publico,
        "MOSTRAR_PUBLICO_HOME": cfg.publico_home == "sempre" or (cfg.publico_home == "auto" and tem_publico),
        "MOSTRAR_PUBLICO_MENU": tem_publico or not cfg.publico_menu_auto,
        "S": Secoes({s.chave: s for s in Secao.objects.all()}),
        "PAGINA": pagina,
        "BASE_URL": base,
        "CANONICAL": base + request.path,
        "MENU_LINHAS": Linha.objects.filter(ativo=True).only("titulo", "slug", "icone", "resumo", "tipo"),
        "LISTA_TOTAL": len(lista) if cfg.catalogo_ativo else 0,
        "IDS_LISTA": set(lista.dados),
        "AVISOS": avisos,
        "AVISOS_MODAL": [a for a in globais if a.formato == "modal"],
        "AVISOS_FAIXA": [a for a in globais if a.formato == "faixa"],
    }
