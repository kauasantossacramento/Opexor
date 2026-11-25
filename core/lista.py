"""Lista de cotação do visitante (como um carrinho, mas sem preços), guardada na sessão."""
from .models import Produto

CHAVE = "lista_cotacao"
MAX_QTD = 999999


class ListaCotacao:
    def __init__(self, request):
        self.session = request.session
        bruto = self.session.get(CHAVE) or {}
        self.dados = {str(k): int(v) for k, v in bruto.items() if str(k).isdigit() and int(v) > 0}

    def _salvar(self):
        self.session[CHAVE] = self.dados
        self.session.modified = True

    def adicionar(self, produto_id, qtd=1, somar=True):
        k = str(produto_id)
        atual = self.dados.get(k, 0) if somar else 0
        self.dados[k] = max(1, min(MAX_QTD, atual + int(qtd)))
        self._salvar()

    def remover(self, produto_id):
        self.dados.pop(str(produto_id), None)
        self._salvar()

    def limpar(self):
        self.dados = {}
        self._salvar()

    def __len__(self):
        return len(self.dados)

    def __contains__(self, produto_id):
        return str(produto_id) in self.dados

    def itens(self):
        """[(produto, quantidade)] somente de produtos que ainda estão visíveis."""
        produtos = Produto.visiveis().in_bulk([int(k) for k in self.dados])
        return [(produtos[int(k)], q) for k, q in self.dados.items() if int(k) in produtos]
