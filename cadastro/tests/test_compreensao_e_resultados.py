from datetime import timedelta
from io import StringIO

from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from cadastro import compreensao, demo
from cadastro.models import Cadastro


class TesteCompreensao(TestCase):
    def test_correcao(self):
        acertos, detalhe = compreensao.corrigir({"perda": "sim", "resgate": "na_hora"})
        self.assertEqual(acertos, 1)
        self.assertEqual([d["acertou"] for d in detalhe], [True, False])
        self.assertEqual(compreensao.corrigir({})[0], 0)

    def test_teste_aparece_e_grava_uma_vez(self):
        self.client.post(reverse("analista_entrar"))
        cadastro = Cadastro.objects.get(perfil_demo="TESTE-001")
        self.client.post(reverse("ver_como_investidor", args=[cadastro.codigo]))
        self.assertContains(self.client.get(reverse("situacao")), "Opcional: ajude a melhorar")
        self.client.post(reverse("situacao"), {"acao": "compreensao", "perda": "sim", "resgate": "30_dias"})
        self.client.post(reverse("situacao"), {"acao": "compreensao", "perda": "nao", "resgate": "1_ano"})
        cadastro.refresh_from_db()
        self.assertEqual(cadastro.compreensao_acertos, 2)
        self.assertContains(self.client.get(reverse("situacao")), "Você acertou 2 de 2")


class TesteResultados(TestCase):
    def test_metricas_ignoram_exemplos_e_nao_mostram_dados_pessoais(self):
        demo.criar_fila_do_analista("v1")  # exemplos: fora da conta
        real = demo.criar_cadastro("v2", "TESTE-001")
        real.enviado_em = real.iniciado_em + timedelta(minutes=3, seconds=20)
        real.estado = Cadastro.Estado.EM_ANALISE
        real.compreensao_acertos = 1
        real.save()
        resposta = self.client.get(reverse("resultados"))
        self.assertContains(resposta, "3 min 20 s")
        self.assertContains(resposta, "1 de 1")
        self.assertContains(resposta, "1 de 2")
        self.assertNotContains(resposta, "Ana Exemplo")


class TesteLimpeza(TestCase):
    def test_apaga_so_os_antigos(self):
        antigo = demo.criar_cadastro("v1", "TESTE-001")
        Cadastro.objects.filter(id=antigo.id).update(iniciado_em=timezone.now() - timedelta(hours=25))
        recente = demo.criar_cadastro("v1", "TESTE-002")
        call_command("limpar_demo", stdout=StringIO())
        self.assertFalse(Cadastro.objects.filter(id=antigo.id).exists())
        self.assertTrue(Cadastro.objects.filter(id=recente.id).exists())
