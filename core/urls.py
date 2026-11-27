from django.urls import path

from . import views

app_name = "core"

urlpatterns = [
    path("", views.home, name="home"),
    path("sobre/", views.sobre, name="sobre"),
    path("solucoes/", views.solucoes, name="solucoes"),
    path("solucoes/<slug:slug>/", views.solucao, name="solucao"),
    path("setor-publico/", views.setor_publico, name="setor_publico"),
    path("cotacao/", views.cotacao, name="cotacao"),
    path("cotacao/enviada/", views.cotacao_enviada, name="cotacao_enviada"),
    path("cotacao/acompanhar/", views.cotacao_acompanhar, name="cotacao_acompanhar"),
    path("seja-fornecedor/", views.fornecedores, name="fornecedores"),
    path("carreiras/", views.carreiras, name="carreiras"),
    path("carreiras/<slug:slug>/", views.vaga, name="vaga"),
    path("noticias/", views.noticias, name="noticias"),
    path("noticias/<slug:slug>/", views.noticia, name="noticia"),
    path("contato/", views.contato, name="contato"),
    path("canal-de-etica/", views.etica, name="etica"),
    path("privacidade/", views.privacidade, name="privacidade"),
]
