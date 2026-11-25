from django.urls import path

from . import views

app_name = "core"

urlpatterns = [
    path("", views.home, name="home"),
    path("a-opexor/", views.sobre, name="sobre"),
    path("solucoes/", views.linhas, name="linhas"),
    path("solucoes/<slug:slug>/", views.linha, name="linha"),
    path("catalogo/", views.catalogo, name="catalogo"),
    path("catalogo/<slug:slug>/", views.produto, name="produto"),
    path("cotacao/", views.cotacao, name="cotacao"),
    path("cotacao/lista/adicionar/", views.lista_adicionar, name="lista_adicionar"),
    path("cotacao/lista/atualizar/", views.lista_atualizar, name="lista_atualizar"),
    path("cotacao/acompanhar/", views.acompanhar, name="acompanhar"),
    path("compras-publicas/", views.publico, name="publico"),
    path("compras-publicas/<slug:slug>/", views.licitacao, name="licitacao"),
    path("compras-publicas/<slug:slug>/sessao.ics", views.licitacao_ics, name="licitacao_ics"),
    path("fornecedores/", views.fornecedores, name="fornecedores"),
    path("fornecedores/<slug:slug>/", views.demanda, name="demanda"),
    path("conteudos/", views.conteudos, name="conteudos"),
    path("conteudos/<slug:slug>/", views.conteudo, name="conteudo"),
    path("contato/", views.contato, name="contato"),
    path("canal-de-etica/", views.etica, name="etica"),
    path("privacidade/", views.privacidade, name="privacidade"),
]
