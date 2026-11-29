from datetime import date

from django import template

register = template.Library()


@register.filter
def nome_do_tipo(tipo):
    from cadastro.dados.matriz import TIPOS_DE_DOCUMENTO
    return TIPOS_DE_DOCUMENTO.get(tipo, tipo)

ROTULOS = {
    "nome": "Nome", "cpf": "CPF", "data_nascimento": "Nascimento", "cep": "CEP",
    "logradouro": "Rua", "numero": "Número", "cidade": "Cidade", "uf": "UF", "data_emissao": "Emitido em",
}


@register.filter
def campos_legiveis(campos):
    """Transforma os campos lidos de um documento em pares (rótulo, valor)."""
    linhas = []
    for chave, valor in (campos or {}).items():
        if chave.startswith("data_") and valor:
            valor = date.fromisoformat(valor).strftime("%d/%m/%Y")
        linhas.append((ROTULOS.get(chave, chave), valor))
    return linhas


@register.filter
def minutos_e_segundos(segundos):
    if segundos is None:
        return ""
    return f"{segundos // 60} min {segundos % 60:02d} s"
