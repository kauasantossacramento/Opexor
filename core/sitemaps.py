from django.contrib.sitemaps import Sitemap
from django.urls import reverse

from .models import ConfiguracaoSite, Conteudo, Demanda, Licitacao, Linha, Produto


class Estaticas(Sitemap):
    changefreq = "weekly"

    PRIORIDADES = {"core:home": 1.0, "core:linhas": 0.9, "core:catalogo": 0.9, "core:cotacao": 0.9,
                   "core:publico": 0.8, "core:fornecedores": 0.7, "core:sobre": 0.7, "core:conteudos": 0.6,
                   "core:contato": 0.6, "core:etica": 0.3, "core:privacidade": 0.2}

    def items(self):
        itens = list(self.PRIORIDADES)
        if not ConfiguracaoSite.carregar().catalogo_ativo:
            itens.remove("core:catalogo")
        return itens

    def location(self, item):
        return reverse(item)

    def priority(self, item):
        return self.PRIORIDADES[item]


class Linhas(Sitemap):
    changefreq, priority = "monthly", 0.8

    def items(self):
        return Linha.objects.filter(ativo=True)


class Produtos(Sitemap):
    changefreq, priority = "weekly", 0.6

    def items(self):
        if not ConfiguracaoSite.carregar().catalogo_ativo:
            return Produto.objects.none()
        return Produto.visiveis()

    def lastmod(self, obj):
        return obj.atualizado_em


class Licitacoes(Sitemap):
    changefreq, priority = "weekly", 0.5

    def items(self):
        return Licitacao.publicadas()

    def lastmod(self, obj):
        return obj.criado_em


class Demandas(Sitemap):
    changefreq, priority = "daily", 0.5

    def items(self):
        return Demanda.abertas()


class Conteudos(Sitemap):
    changefreq, priority = "monthly", 0.6

    def items(self):
        return Conteudo.objects.filter(publicado=True)

    def lastmod(self, obj):
        return obj.atualizado_em


SITEMAPS = {"paginas": Estaticas, "linhas": Linhas, "produtos": Produtos, "compras-publicas": Licitacoes,
            "fornecedores": Demandas, "conteudos": Conteudos}
