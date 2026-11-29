"""Criação dos cadastros de demonstração a partir dos perfis fictícios."""

from datetime import date

from django.utils import timezone

from . import conferencia
from .dados.cep import buscar_cep
from .dados.perfis import PERFIS
from .models import Cadastro, Evento


def criar_cadastro(visitante, perfil=None):
    """Cria um cadastro em rascunho, vazio ou com os dados de um perfil fictício."""
    cadastro = Cadastro(visitante=visitante, codigo=Cadastro.novo_codigo(), perfil_demo=perfil or "")
    if perfil:
        dados = PERFIS[perfil]
        endereco = buscar_cep(dados["cep"])
        cadastro.codigo = Cadastro.novo_codigo(perfil)
        cadastro.nome = dados["nome"]
        cadastro.cpf = dados["cpf"]
        cadastro.data_nascimento = date.fromisoformat(dados["data_nascimento"])
        cadastro.cep = dados["cep"]
        cadastro.logradouro = endereco["logradouro"]
        cadastro.bairro = endereco["bairro"]
        cadastro.cidade = endereco["cidade"]
        cadastro.uf = endereco["uf"]
        cadastro.numero = dados["numero"]
        cadastro.complemento = dados["complemento"]
        cadastro.residente_fiscal_brasil = dados["residente_fiscal_brasil"]
        cadastro.pais_residencia_fiscal = dados["pais_residencia_fiscal"]
        cadastro.origem_recursos = dados["origem_recursos"]
        cadastro.faixa_valor = dados["faixa_valor"]
    cadastro.save()
    origem = f"com o perfil fictício {perfil}" if perfil else "com dados em branco"
    Evento.objects.create(cadastro=cadastro, autor=Evento.Autor.INVESTIDOR, texto=f"Cadastro iniciado {origem}.")
    return cadastro


def criar_fila_do_analista(visitante):
    """Três cadastros já enviados, um em cada situação, para o painel do analista."""
    criados = []
    for perfil, dados in PERFIS.items():
        cadastro = criar_cadastro(visitante, perfil)
        for tipo, chave in dados["documentos"].items():
            documento = conferencia.ler_documento(cadastro, tipo, chave)
            if documento.status == documento.Status.AGUARDANDO_CONFIRMACAO:
                conferencia.confirmar_leitura(documento)
        cadastro.exemplo_automatico = True
        cadastro.aceite_termos = True
        cadastro.aceite_em = timezone.now()
        cadastro.etapa_maxima = 8
        cadastro.save()
        conferencia.enviar(cadastro)
        criados.append(cadastro)
    return criados
