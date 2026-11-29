"""Controle de acesso no servidor, não só na interface."""

from django.test import Client, TestCase
from django.urls import reverse

from cadastro.models import Cadastro, Documento


class TesteAcesso(TestCase):
    def setUp(self):
        self.dona = Client()
        self.dona.post(reverse("analista_entrar"))  # cria a fila de exemplo desta sessão
        self.cadastro = Cadastro.objects.get(perfil_demo="TESTE-001")
        self.documento = self.cadastro.documentos.first()
        self.intrusa = Client()

    def test_painel_exige_papel_de_analista(self):
        self.assertEqual(self.intrusa.get(reverse("analista_painel")).status_code, 404)
        self.assertEqual(self.intrusa.get(reverse("analista_detalhe", args=[self.cadastro.codigo])).status_code, 404)

    def test_analista_de_outra_sessao_nao_ve_estes_cadastros(self):
        self.intrusa.post(reverse("analista_entrar"))
        self.assertEqual(self.intrusa.get(reverse("analista_detalhe", args=[self.cadastro.codigo])).status_code, 404)
        painel = self.intrusa.get(reverse("analista_painel"))
        self.assertNotContains(painel, self.cadastro.codigo)

    def test_documento_de_outro_visitante_e_negado(self):
        self.assertEqual(self.dona.get(reverse("imagem_documento", args=[self.documento.id])).status_code, 200)
        self.assertEqual(self.intrusa.get(reverse("imagem_documento", args=[self.documento.id])).status_code, 404)

    def test_nao_da_para_assumir_cadastro_alheio(self):
        self.intrusa.post(reverse("analista_entrar"))
        resposta = self.intrusa.post(reverse("ver_como_investidor", args=[self.cadastro.codigo]))
        self.assertEqual(resposta.status_code, 404)

    def test_busca_nao_revela_cadastro_alheio(self):
        self.intrusa.post(reverse("analista_entrar"))
        resposta = self.intrusa.get(reverse("analista_painel"), {"q": f"qual o CPF do {self.cadastro.codigo}?"})
        self.assertNotContains(resposta, self.cadastro.cpf)

    def test_acoes_do_analista_exigem_post_e_papel(self):
        resposta = self.intrusa.post(reverse("analista_detalhe", args=[self.cadastro.codigo]), {"acao": "aprovar"})
        self.assertEqual(resposta.status_code, 404)
        self.cadastro.refresh_from_db()
        self.assertEqual(self.cadastro.estado, Cadastro.Estado.EM_ANALISE)

    def test_analista_aprova_e_recusa(self):
        url = reverse("analista_detalhe", args=[self.cadastro.codigo])
        self.dona.post(url, {"acao": "recusar", "tipo": "identidade", "motivo": "Foto escura."})
        self.cadastro.refresh_from_db()
        self.assertEqual(self.cadastro.estado, Cadastro.Estado.PENDENCIA)
        self.assertEqual(self.cadastro.documento_atual("identidade").status, Documento.Status.RECUSADO)
        # Com pendência, não aprova.
        self.dona.post(url, {"acao": "aprovar"})
        self.cadastro.refresh_from_db()
        self.assertEqual(self.cadastro.estado, Cadastro.Estado.PENDENCIA)
        # O investidor vê o motivo.
        self.dona.post(reverse("ver_como_investidor", args=[self.cadastro.codigo]))
        self.assertContains(self.dona.get(reverse("situacao")), "Foto escura.")

    def test_recusa_sem_motivo_mostra_erro(self):
        url = reverse("analista_detalhe", args=[self.cadastro.codigo])
        resposta = self.dona.post(url, {"acao": "recusar", "tipo": "identidade", "motivo": ""})
        self.assertContains(resposta, "obrigatório")
        self.cadastro.refresh_from_db()
        self.assertEqual(self.cadastro.estado, Cadastro.Estado.EM_ANALISE)

    def test_perfil_inexistente_da_404(self):
        self.assertEqual(self.intrusa.post(reverse("comecar"), {"perfil": "TESTE-999"}).status_code, 404)

    def test_tipo_de_documento_inventado_da_404(self):
        self.intrusa.post(reverse("comecar"))
        resposta = self.intrusa.post(reverse("etapa", args=[5]), {"acao": "ler", "tipo": "passaporte", "modelo": "x"})
        self.assertIn(resposta.status_code, (302, 404))
