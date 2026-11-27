from django.contrib.sitemaps import Sitemap
from django.urls import reverse

from .models import Noticia, Solucao, Vaga


class Estaticas(Sitemap):
    changefreq = "monthly"
    PRIORIDADES = {"core:home": 1.0, "core:solucoes": 0.9, "core:cotacao": 0.9, "core:setor_publico": 0.8}

    def items(self):
        return ["core:home", "core:sobre", "core:solucoes", "core:setor_publico", "core:cotacao",
                "core:fornecedores", "core:carreiras", "core:noticias", "core:contato", "core:etica",
                "core:privacidade"]

    def location(self, item):
        return reverse(item)

    def priority(self, item):
        return self.PRIORIDADES.get(item, 0.6)


class Solucoes(Sitemap):
    changefreq = "monthly"
    priority = 0.8

    def items(self):
        return Solucao.objects.filter(ativo=True)


class Noticias(Sitemap):
    changefreq = "weekly"
    priority = 0.6

    def items(self):
        return Noticia.objects.filter(publicado=True)

    def lastmod(self, obj):
        return obj.atualizado_em


class Vagas(Sitemap):
    changefreq = "weekly"
    priority = 0.5

    def items(self):
        return Vaga.abertas()


SITEMAPS = {"paginas": Estaticas, "solucoes": Solucoes, "noticias": Noticias, "vagas": Vagas}
