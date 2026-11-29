from datetime import date

from django.core.exceptions import ValidationError
from django.test import SimpleTestCase

from cadastro.validadores import (CPFS_DE_DEMONSTRACAO, digitos_verificadores_ok, idade_em, validar_cep,
                                  validar_cpf, validar_nascimento, validar_nome)


def cpf_valido_gerado(base):
    """Calcula os dígitos verificadores; evita deixar um CPF válido fixo no código."""
    digitos = base
    for posicao in (9, 10):
        soma = sum(int(digitos[i]) * (posicao + 1 - i) for i in range(posicao))
        resto = (soma * 10) % 11
        digitos += str(0 if resto == 10 else resto)
    return digitos


class TesteCpf(SimpleTestCase):
    def test_cpfs_de_demonstracao_nao_podem_ser_reais(self):
        for cpf in CPFS_DE_DEMONSTRACAO:
            self.assertFalse(digitos_verificadores_ok(cpf), cpf)

    def test_cpf_de_demonstracao_e_aceito_e_formatado(self):
        self.assertEqual(validar_cpf("12345678900"), "123.456.789-00")

    def test_cpf_com_digitos_corretos_e_aceito(self):
        cpf = cpf_valido_gerado("907132485")
        self.assertTrue(digitos_verificadores_ok(cpf))
        self.assertEqual(validar_cpf(cpf), f"{cpf[:3]}.{cpf[3:6]}.{cpf[6:9]}-{cpf[9:]}")

    def test_cpf_errado_explica_como_corrigir(self):
        for errado in ["123", "123.456.789-01", "111.111.111-11", ""]:
            with self.assertRaises(ValidationError, msg=errado):
                validar_cpf(errado)


class TesteDatas(SimpleTestCase):
    hoje = date(2026, 11, 28)

    def test_idade_conta_o_aniversario(self):
        self.assertEqual(idade_em(date(2008, 11, 28), self.hoje), 18)
        self.assertEqual(idade_em(date(2008, 11, 29), self.hoje), 17)

    def test_datas_recusadas(self):
        for data in [date(2027, 1, 1), date(2010, 1, 1), date(1900, 1, 1)]:
            with self.assertRaises(ValidationError, msg=str(data)):
                validar_nascimento(data, self.hoje)

    def test_maior_de_idade_aceito(self):
        self.assertEqual(validar_nascimento(date(1990, 3, 15), self.hoje), date(1990, 3, 15))


class TesteCepENome(SimpleTestCase):
    def test_cep_da_tabela_ficticia(self):
        self.assertEqual(validar_cep("99001000"), "99001-000")

    def test_cep_fora_da_tabela_ou_mal_digitado(self):
        for errado in ["1234", "01001-000", "abc"]:
            with self.assertRaises(ValidationError, msg=errado):
                validar_cep(errado)

    def test_nome_precisa_de_sobrenome(self):
        with self.assertRaises(ValidationError):
            validar_nome("Ana")
        self.assertEqual(validar_nome("  Ana   Souza "), "Ana Souza")
