"""Regressão: esquecer um documento, enviar, voltar e anexar depois."""

from django.test import TestCase
from django.urls import reverse

from cadastro.models import Cadastro


class TesteEsqueciUmDocumento(TestCase):
    def test_anexar_depois_conclui_o_envio(self):
        self.client.post(reverse("comecar"), {"perfil": "TESTE-001"})
        cadastro = Cadastro.objects.get()
        self.client.post(reverse("etapa", args=[2]), {"nome": cadastro.nome, "cpf": cadastro.cpf,
                                                      "data_nascimento": cadastro.data_nascimento.isoformat()})
        self.client.post(reverse("etapa", args=[3]), {"cep": cadastro.cep, "numero": cadastro.numero,
                                                      "residente_fiscal_brasil": "sim"})
        self.client.post(reverse("etapa", args=[4]), {"origem_recursos": "salario", "faixa_valor": "ate_50mil"})
        # Só a identidade; o comprovante fica esquecido.
        self.client.post(reverse("etapa", args=[5]), {"acao": "ler", "tipo": "identidade", "modelo": "identidade_ana"})
        self.client.post(reverse("etapa", args=[5]), {"acao": "confirmar", "tipo": "identidade"})
        self.client.post(reverse("etapa", args=[5]), {"acao": "continuar"})
        self.client.post(reverse("etapa", args=[6]), {"aceite": "on"})
        self.client.post(reverse("etapa", args=[7]))
        self.assertContains(self.client.get(reverse("situacao")), "Falta uma coisa")

        # Volta, anexa o comprovante e segue pelo botão da tela de documentos.
        self.client.post(reverse("etapa", args=[5]), {"acao": "ler", "tipo": "comprovante_endereco", "modelo": "comprovante_ana"})
        self.client.post(reverse("etapa", args=[5]), {"acao": "confirmar", "tipo": "comprovante_endereco"})
        resposta = self.client.post(reverse("etapa", args=[5]), {"acao": "continuar"}, follow=True)
        self.assertContains(resposta, "Seu cadastro foi enviado")
        cadastro.refresh_from_db()
        self.assertEqual(cadastro.estado, Cadastro.Estado.EM_ANALISE)

    def abrir_como_investidor(self, perfil):
        self.client.post(reverse("analista_entrar"))  # cria os exemplos deste navegador
        cadastro = Cadastro.objects.get(perfil_demo=perfil)
        self.client.post(reverse("ver_como_investidor", args=[cadastro.codigo]))
        return cadastro

    def test_situacao_sem_nada_pendente_oferece_reenvio(self):
        # Se a pessoa resolver por outro caminho, a situação não pode virar beco sem saída.
        from cadastro import conferencia
        cadastro = self.abrir_como_investidor("TESTE-002")
        novo = conferencia.ler_documento(cadastro, "comprovante_endereco", "comprovante_bruno")
        conferencia.confirmar_leitura(novo)
        self.assertContains(self.client.get(reverse("situacao")), "Enviar para análise")
        self.client.post(reverse("situacao"), {"acao": "reenviar"})
        cadastro.refresh_from_db()
        self.assertEqual(cadastro.estado, Cadastro.Estado.EM_ANALISE)

    def test_perguntas_nao_aparecem_com_pendencia(self):
        self.abrir_como_investidor("TESTE-002")
        self.assertNotContains(self.client.get(reverse("situacao")), "Opcional: ajude")

    def test_conclusao_clara_e_perguntas_opcionais(self):
        self.abrir_como_investidor("TESTE-001")
        resposta = self.client.get(reverse("situacao"))
        self.assertContains(resposta, "Pronto! Seu cadastro foi enviado")
        self.assertContains(resposta, "não mudam nada")
