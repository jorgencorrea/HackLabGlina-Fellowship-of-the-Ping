from django.urls import path

from . import views

urlpatterns = [
    path("", views.inicio, name="inicio"),
    path("comecar/", views.comecar, name="comecar"),
    path("recomecar/", views.recomecar, name="recomecar"),
    path("cadastro/<int:etapa>/", views.etapa, name="etapa"),
    path("cadastro/situacao/", views.situacao, name="situacao"),
    path("documentos-de-teste/", views.documentos_de_teste, name="documentos_de_teste"),
    path("resultados/", views.resultados, name="resultados"),
    path("por-que-pedimos/", views.por_que_pedimos, name="por_que"),
    path("galeria/<slug:chave>.svg", views.imagem_galeria, name="imagem_galeria"),
    path("documento/<int:documento_id>.svg", views.imagem_documento, name="imagem_documento"),
    path("analista/entrar/", views.analista_entrar, name="analista_entrar"),
    path("analista/sair/", views.analista_sair, name="analista_sair"),
    path("analista/", views.analista_painel, name="analista_painel"),
    path("analista/<str:codigo>/", views.analista_detalhe, name="analista_detalhe"),
    path("analista/<str:codigo>/ver-como-investidor/", views.ver_como_investidor, name="ver_como_investidor"),
]
