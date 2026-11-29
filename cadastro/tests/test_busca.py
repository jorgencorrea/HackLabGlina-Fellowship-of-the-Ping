from django.test import TestCase

from cadastro import busca, demo
from cadastro.models import Cadastro


class TesteBusca(TestCase):
    def setUp(self):
        demo.criar_fila_do_analista("v1")
        self.cadastros = Cadastro.objects.filter(visitante="v1")

    def perguntar(self, texto):
        return busca.responder(texto, self.cadastros)

    def test_endereco_cita_ficha_e_comprovante(self):
        resposta = self.perguntar("qual o endereço do TESTE-001?")
        self.assertIn("Rua das Cotas", resposta["resposta"])
        self.assertIn("comprovante", resposta["fonte"])

    def test_endereco_divergente_aparece_dos_dois_lados(self):
        resposta = self.perguntar("onde mora o TESTE-003?")
        self.assertIn("Travessa da Carteira", resposta["resposta"])
        self.assertIn("Rua do Extrato", resposta["resposta"])

    def test_o_que_falta(self):
        self.assertIn("Ilegível", self.perguntar("o que falta no teste-002?")["resposta"])
        self.assertIn("Nenhum", self.perguntar("o que falta no TESTE-001?")["resposta"])

    def test_lista_de_pendencias(self):
        resposta = self.perguntar("quais cadastros têm pendência?")
        self.assertIn("TESTE-002", resposta["resposta"])
        self.assertNotIn("TESTE-001", resposta["resposta"])

    def test_nao_inventa_quando_nao_entende(self):
        self.assertIn("Não entendi", self.perguntar("qual a cor favorita?")["resposta"])
        self.assertIn("não entendi", self.perguntar("qual a cor favorita do TESTE-001?")["resposta"])

    def test_codigo_inexistente(self):
        self.assertIn("Não há cadastro", self.perguntar("qual o CPF do TESTE-999?")["resposta"])

    def test_pergunta_vazia(self):
        self.assertIsNone(self.perguntar("   "))
