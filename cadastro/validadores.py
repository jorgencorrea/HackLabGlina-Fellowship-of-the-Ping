"""Validações de campo. Cada função levanta ValidationError com uma
mensagem que diz o problema e como corrigir."""

from datetime import date

from django.core.exceptions import ValidationError

from .dados.cep import buscar_cep, normalizar_cep

# CPFs dos perfis de demonstração. São de propósito INVÁLIDOS pelos
# dígitos verificadores, então não podem pertencer a uma pessoa real.
# Pendente: confirmar com a organização qual CPF de teste usar.
CPFS_DE_DEMONSTRACAO = {"12345678900", "23456789000", "34567890100"}

IDADE_MINIMA = 18


def so_digitos(texto):
    return "".join(c for c in str(texto) if c.isdigit())


def formatar_cpf(digitos):
    return f"{digitos[:3]}.{digitos[3:6]}.{digitos[6:9]}-{digitos[9:]}"


def digitos_verificadores_ok(digitos):
    """Confere os dois dígitos verificadores do CPF (regra da Receita)."""
    if len(digitos) != 11 or digitos == digitos[0] * 11:
        return False
    for posicao in (9, 10):
        soma = sum(int(digitos[i]) * (posicao + 1 - i) for i in range(posicao))
        resto = (soma * 10) % 11
        if resto == 10:
            resto = 0
        if resto != int(digitos[posicao]):
            return False
    return True


def validar_cpf(texto):
    """Devolve o CPF formatado. Aceita os CPFs de demonstração."""
    digitos = so_digitos(texto)
    if len(digitos) != 11:
        raise ValidationError("O CPF precisa ter 11 números. Exemplo: 123.456.789-00.")
    if digitos in CPFS_DE_DEMONSTRACAO:
        return formatar_cpf(digitos)
    if not digitos_verificadores_ok(digitos):
        raise ValidationError(
            "Este CPF não existe: os dois últimos números não conferem. "
            "Confira a digitação ou use um perfil de teste."
        )
    return formatar_cpf(digitos)


def idade_em(nascimento, hoje):
    anos = hoje.year - nascimento.year
    if (hoje.month, hoje.day) < (nascimento.month, nascimento.day):
        anos -= 1
    return anos


def validar_nascimento(nascimento, hoje=None):
    hoje = hoje or date.today()
    if nascimento > hoje:
        raise ValidationError("A data de nascimento está no futuro. Use o formato dia/mês/ano.")
    idade = idade_em(nascimento, hoje)
    if idade > 120:
        raise ValidationError("Confira o ano de nascimento: a idade passou de 120 anos.")
    if idade < IDADE_MINIMA:
        raise ValidationError(
            "No cenário fictício, só maiores de 18 anos fazem o cadastro sozinhos. "
            "Menores precisam de um responsável."
        )
    return nascimento


def validar_cep(texto):
    """Devolve o CEP formatado se ele existir na tabela fictícia."""
    cep = normalizar_cep(texto)
    if cep is None:
        raise ValidationError("O CEP precisa ter 8 números. Exemplo: 99001-000.")
    if buscar_cep(cep) is None:
        raise ValidationError(
            "Não encontramos este CEP na tabela fictícia da demonstração. "
            "Use um dos CEPs de exemplo, como 99001-000."
        )
    return cep


def validar_nome(texto):
    partes = str(texto).split()
    if len(partes) < 2:
        raise ValidationError("Escreva nome e sobrenome, como aparece no documento.")
    return " ".join(partes)
