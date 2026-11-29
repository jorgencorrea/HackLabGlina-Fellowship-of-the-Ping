"""Busca em linguagem natural no cofre, por palavras-chave (sem IA).

Entende perguntas como "qual o endereço do TESTE-001?" ou
"quais cadastros têm pendência?". Cada resposta diz de onde veio.
Quando não entende, diz isso e dá exemplos, em vez de adivinhar.
"""

import re

from . import conferencia
from .conferencia import normalizar
from .dados.matriz import TIPOS_DE_DOCUMENTO
from .models import Cadastro

EXEMPLOS = [
    "qual o endereço do TESTE-001?",
    "qual o CPF do TESTE-003?",
    "o que falta no TESTE-002?",
    "quais cadastros têm pendência?",
]

CODIGO = re.compile(r"\b((?:TESTE-\d{3}|CAD)(?:-[0-9A-F]{6})?)\b", re.IGNORECASE)


def _resposta(texto, fonte):
    return {"resposta": texto, "fonte": fonte}


def _encontrar(codigo, cadastros):
    codigo = codigo.upper()
    for cadastro in cadastros:
        if cadastro.codigo == codigo or cadastro.codigo.startswith(codigo + "-"):
            return cadastro
    return None


def responder(pergunta, cadastros):
    """cadastros: só os que quem pergunta pode ver."""
    texto = normalizar(pergunta)
    if not texto:
        return None
    cadastros = list(cadastros)

    achado = CODIGO.search(pergunta)
    if achado is None:
        if "pendencia" in texto or "pendente" in texto:
            lista = [c.codigo for c in cadastros if c.estado == Cadastro.Estado.PENDENCIA]
            return _resposta(", ".join(lista) or "Nenhum cadastro com pendência.", "Situação dos cadastros")
        if "analise" in texto:
            lista = [c.codigo for c in cadastros if c.estado == Cadastro.Estado.EM_ANALISE]
            return _resposta(", ".join(lista) or "Nenhum cadastro em análise.", "Situação dos cadastros")
        return _resposta(
            "Não entendi a pergunta. Inclua o código do cadastro. Exemplos: " + "; ".join(EXEMPLOS),
            "Busca por palavras-chave (sem IA)",
        )

    cadastro = _encontrar(achado.group(1), cadastros)
    if cadastro is None:
        return _resposta(f"Não há cadastro {achado.group(1).upper()} entre os que você pode ver.", "Cofre")

    if "endereco" in texto or "mora" in texto:
        comprovante = cadastro.documento_atual("comprovante_endereco")
        ficha = f"{cadastro.logradouro}, {cadastro.numero} {cadastro.complemento} — {cadastro.cidade}/{cadastro.uf}, CEP {cadastro.cep}"
        fonte = "Ficha cadastral"
        if comprovante and comprovante.campos.get("cep"):
            c = comprovante.campos
            ficha += f". No comprovante v{comprovante.versao}: {c['logradouro']}, {c['numero']}, CEP {c['cep']}"
            fonte += f" e comprovante de endereço v{comprovante.versao}"
        return _resposta(ficha, fonte)
    if "cpf" in texto:
        return _resposta(cadastro.cpf, "Ficha cadastral, conferida com o documento de identidade")
    if "nascimento" in texto or "idade" in texto:
        return _resposta(f"{cadastro.data_nascimento:%d/%m/%Y}", "Ficha cadastral")
    if "falta" in texto or "pendencia" in texto or "pendente" in texto or "vencid" in texto:
        problemas = [f"{l['nome']}: {l['situacao']}" for l in conferencia.checklist(cadastro) if l["situacao"] != "OK"]
        return _resposta("; ".join(problemas) or "Nenhum documento faltando ou vencido.", "Checklist de documentos")
    if "documento" in texto:
        docs = [f"{TIPOS_DE_DOCUMENTO[d.tipo]} v{d.versao} ({d.get_status_display()})" for d in cadastro.documentos.all()]
        return _resposta("; ".join(docs) or "Nenhum documento enviado.", "Cofre de documentos")
    if "situacao" in texto or "estado" in texto or "status" in texto:
        return _resposta(cadastro.get_estado_display(), "Histórico do cadastro")
    return _resposta(
        f"Encontrei o {cadastro.codigo}, mas não entendi o que você quer saber. Pergunte por endereço, CPF, nascimento, documentos, o que falta ou situação.",
        "Busca por palavras-chave (sem IA)",
    )
