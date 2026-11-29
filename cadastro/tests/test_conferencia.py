from datetime import date, timedelta

from django.test import TestCase

from cadastro import conferencia, demo
from cadastro.models import Cadastro, Documento


def resultados(cadastro):
    return {c.item: c.resultado for c in conferencia.conferir(cadastro)}


class TesteFilaDeDemonstracao(TestCase):
    def setUp(self):
        self.cadastros = {c.perfil_demo: c for c in demo.criar_fila_do_analista("v1")}

    def test_teste_001_passa_e_espera_aprovacao_humana(self):
        cadastro = self.cadastros["TESTE-001"]
        self.assertEqual(cadastro.estado, Cadastro.Estado.EM_ANALISE)
        self.assertEqual(set(resultados(cadastro).values()), {conferencia.OK})
        self.assertIn("aprovar", conferencia.parecer(conferencia.conferir(cadastro)))

    def test_teste_002_fica_com_pendencia_de_comprovante(self):
        cadastro = self.cadastros["TESTE-002"]
        self.assertEqual(cadastro.estado, Cadastro.Estado.PENDENCIA)
        self.assertEqual(resultados(cadastro)["Comprovante de endereço"], conferencia.PENDENCIA)

    def test_teste_003_vai_para_revisao_so_pelo_endereco(self):
        cadastro = self.cadastros["TESTE-003"]
        self.assertEqual(cadastro.estado, Cadastro.Estado.EM_ANALISE)
        revisoes = [item for item, r in resultados(cadastro).items() if r == conferencia.REVISAO]
        self.assertEqual(revisoes, ["Comprovante de endereço"])

    def test_reenvio_guarda_a_versao_antiga(self):
        cadastro = self.cadastros["TESTE-002"]
        novo = conferencia.ler_documento(cadastro, "comprovante_endereco", "comprovante_bruno")
        conferencia.confirmar_leitura(novo)
        conferencia.enviar(cadastro)
        cadastro.refresh_from_db()
        self.assertEqual(cadastro.estado, Cadastro.Estado.EM_ANALISE)
        versoes = list(cadastro.documentos.filter(tipo="comprovante_endereco").values_list("versao", "status"))
        self.assertEqual(versoes, [(2, Documento.Status.LIDO), (1, Documento.Status.ILEGIVEL)])

    def test_analista_recusa_e_depois_aprova(self):
        cadastro = self.cadastros["TESTE-001"]
        documento = cadastro.documento_atual("identidade")
        conferencia.recusar_documento(documento, "Foto escura.")
        cadastro.refresh_from_db()
        self.assertEqual(cadastro.estado, Cadastro.Estado.PENDENCIA)
        self.assertEqual(resultados(cadastro)["Documento de identidade"], conferencia.PENDENCIA)
        novo = conferencia.ler_documento(cadastro, "identidade", "identidade_ana")
        conferencia.confirmar_leitura(novo)
        conferencia.enviar(cadastro)
        conferencia.aprovar(cadastro)
        self.assertEqual(cadastro.estado, Cadastro.Estado.CONCLUIDO)

    def test_aprovar_cadastro_com_pendencia_e_proibido(self):
        with self.assertRaises(ValueError):
            conferencia.aprovar(self.cadastros["TESTE-002"])

    def test_historico_registra_cada_mudanca_de_estado(self):
        cadastro = self.cadastros["TESTE-002"]
        mudancas = list(cadastro.eventos.exclude(estado_novo="").values_list("estado_anterior", "estado_novo"))
        self.assertEqual(mudancas, [("rascunho", "enviado"), ("enviado", "pendencia")])


class TesteRegrasDeConferencia(TestCase):
    def setUp(self):
        self.cadastro = demo.criar_cadastro("v1", "TESTE-001")

    def test_comprovante_vencido_vira_pendencia(self):
        documento = conferencia.ler_documento(self.cadastro, "comprovante_endereco", "comprovante_ana_antigo")
        conferencia.confirmar_leitura(documento)
        self.assertEqual(resultados(self.cadastro)["Comprovante de endereço"], conferencia.PENDENCIA)
        situacao = {l["tipo"]: l["situacao"] for l in conferencia.checklist(self.cadastro)}
        self.assertEqual(situacao["comprovante_endereco"], "Vencido")

    def test_comprovante_vence_com_o_tempo(self):
        documento = conferencia.ler_documento(self.cadastro, "comprovante_endereco", "comprovante_ana")
        conferencia.confirmar_leitura(documento)
        daqui_a_100_dias = date.today() + timedelta(days=100)
        self.assertEqual(conferencia.conferir_comprovante(self.cadastro, daqui_a_100_dias).resultado, conferencia.PENDENCIA)

    def test_documento_sem_confirmacao_vira_pendencia(self):
        conferencia.ler_documento(self.cadastro, "identidade", "identidade_ana")
        self.assertEqual(resultados(self.cadastro)["Documento de identidade"], conferencia.PENDENCIA)

    def test_identidade_de_outra_pessoa_vai_para_revisao(self):
        documento = conferencia.ler_documento(self.cadastro, "identidade", "identidade_bruno")
        conferencia.confirmar_leitura(documento)
        conferencia_id = conferencia.conferir_identidade(self.cadastro)
        self.assertEqual(conferencia_id.resultado, conferencia.REVISAO)
        self.assertIn("nome", conferencia_id.detalhe)

    def test_comparacao_ignora_acento_e_maiuscula(self):
        self.assertEqual(conferencia.normalizar("  ÁNA  exemplo "), "ana exemplo")

    def test_residencia_fiscal_no_exterior_e_valor_alto_vao_para_pessoa(self):
        self.cadastro.residente_fiscal_brasil = False
        self.cadastro.pais_residencia_fiscal = "Portugal"
        self.cadastro.faixa_valor = Cadastro.Faixa.ACIMA_200MIL
        self.assertEqual(conferencia.conferir_residencia_fiscal(self.cadastro).resultado, conferencia.REVISAO)
        self.assertEqual(conferencia.conferir_origem(self.cadastro).resultado, conferencia.REVISAO)

    def test_cpf_fora_da_base_simulada_vai_para_pessoa(self):
        self.cadastro.cpf = "907.132.485-00"
        self.assertEqual(conferencia.conferir_base_simulada(self.cadastro).resultado, conferencia.REVISAO)

    def test_documento_do_tipo_errado_e_rejeitado(self):
        with self.assertRaises(ValueError):
            conferencia.ler_documento(self.cadastro, "identidade", "comprovante_ana")
