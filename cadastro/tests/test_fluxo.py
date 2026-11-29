"""Percorre as telas como uma pessoa faria, pelo navegador simulado do Django."""

from django.test import TestCase
from django.urls import reverse

from cadastro.models import Cadastro, Documento


class TesteFluxoCompleto(TestCase):
    def percorrer_ate_revisao(self, perfil="TESTE-001"):
        self.client.post(reverse("comecar"), {"perfil": perfil})
        cadastro = Cadastro.objects.get()
        self.client.post(reverse("etapa", args=[2]), {"nome": cadastro.nome, "cpf": cadastro.cpf,
                                                      "data_nascimento": cadastro.data_nascimento.isoformat()})
        self.client.post(reverse("etapa", args=[3]), {"cep": cadastro.cep, "numero": cadastro.numero,
                                                      "residente_fiscal_brasil": "sim"})
        self.client.post(reverse("etapa", args=[4]), {"origem_recursos": cadastro.origem_recursos,
                                                      "faixa_valor": cadastro.faixa_valor})
        return cadastro

    def escolher_documentos(self, identidade, comprovante, confirmar=True):
        for tipo, modelo in [("identidade", identidade), ("comprovante_endereco", comprovante)]:
            self.client.post(reverse("etapa", args=[5]), {"acao": "ler", "tipo": tipo, "modelo": modelo})
            if confirmar:
                self.client.post(reverse("etapa", args=[5]), {"acao": "confirmar", "tipo": tipo})
        self.client.post(reverse("etapa", args=[5]), {"acao": "continuar"})
        self.client.post(reverse("etapa", args=[6]), {"aceite": "on"})

    def test_inicio_oferece_perfis_e_painel(self):
        resposta = self.client.get(reverse("inicio"))
        for texto in ["TESTE-001", "TESTE-002", "TESTE-003", "Entrar no painel do analista", "Etapa 1 de 8"]:
            self.assertContains(resposta, texto)

    def test_caminho_feliz_teste_001(self):
        cadastro = self.percorrer_ate_revisao()
        self.escolher_documentos("identidade_ana", "comprovante_ana")
        revisao = self.client.get(reverse("etapa", args=[7]))
        self.assertContains(revisao, "Rua das Cotas")
        self.assertContains(revisao, "Lido e confirmado")
        resposta = self.client.post(reverse("etapa", args=[7]))
        self.assertRedirects(resposta, reverse("situacao"))
        cadastro.refresh_from_db()
        self.assertEqual(cadastro.estado, Cadastro.Estado.EM_ANALISE)
        situacao = self.client.get(reverse("situacao"))
        self.assertContains(situacao, "Seu cadastro foi enviado")
        self.assertContains(situacao, "Você levou")
        self.assertNotContains(situacao, "Você precisa agir")

    def test_teste_002_mostra_erro_e_permite_reenviar(self):
        cadastro = self.percorrer_ate_revisao("TESTE-002")
        self.escolher_documentos("identidade_bruno", "comprovante_bruno_cortado")
        tela = self.client.get(reverse("etapa", args=[5]))
        self.assertContains(tela, "Não conseguimos ler o endereço")
        self.client.post(reverse("etapa", args=[7]))
        cadastro.refresh_from_db()
        self.assertEqual(cadastro.estado, Cadastro.Estado.PENDENCIA)
        situacao = self.client.get(reverse("situacao"))
        self.assertContains(situacao, "Você precisa agir")
        self.assertContains(situacao, "Resolver agora")
        # Reenvia o comprovante pela tela 5, que fica liberada só para isso.
        self.client.post(reverse("etapa", args=[5]), {"acao": "ler", "tipo": "comprovante_endereco", "modelo": "comprovante_bruno"})
        self.client.post(reverse("etapa", args=[5]), {"acao": "confirmar", "tipo": "comprovante_endereco"})
        self.client.post(reverse("situacao"), {"acao": "reenviar"})
        cadastro.refresh_from_db()
        self.assertEqual(cadastro.estado, Cadastro.Estado.EM_ANALISE)
        self.assertEqual(cadastro.documentos.filter(tipo="comprovante_endereco").count(), 2)

    def test_teste_003_avisa_revisao_humana(self):
        self.percorrer_ate_revisao("TESTE-003")
        self.escolher_documentos("identidade_carla", "comprovante_carla_outro_endereco")
        self.client.post(reverse("etapa", args=[7]))
        situacao = self.client.get(reverse("situacao"))
        self.assertContains(situacao, "Com uma pessoa da equipe")
        self.assertContains(situacao, "Diferente da ficha em: endereço")

    def test_erros_de_campo_aparecem_e_nada_e_salvo(self):
        self.client.post(reverse("comecar"))
        resposta = self.client.post(reverse("etapa", args=[2]), {"nome": "Ana", "cpf": "111", "data_nascimento": ""})
        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, "nome e sobrenome")
        self.assertContains(resposta, "11 números")
        self.assertContains(resposta, 'aria-invalid="true"')
        self.assertEqual(Cadastro.objects.get().nome, "")

    def test_buscar_cep_mostra_rua_sem_salvar(self):
        self.percorrer_ate_revisao()
        resposta = self.client.post(reverse("etapa", args=[3]), {"acao": "buscar_cep", "cep": "99002000"})
        self.assertContains(resposta, "Avenida do Câmbio")
        resposta = self.client.post(reverse("etapa", args=[3]), {"acao": "buscar_cep", "cep": "01001-000"})
        self.assertContains(resposta, "tabela fictícia")
        self.assertEqual(Cadastro.objects.get().cep, "99001-000")

    def test_residencia_fora_exige_pais(self):
        self.client.post(reverse("comecar"), {"perfil": "TESTE-001"})
        self.client.post(reverse("etapa", args=[2]), {"nome": "Ana Exemplo Souza", "cpf": "123.456.789-00",
                                                      "data_nascimento": "1990-03-15"})
        resposta = self.client.post(reverse("etapa", args=[3]), {"cep": "99001-000", "numero": "1", "residente_fiscal_brasil": "nao"})
        self.assertContains(resposta, "Informe o país")

    def test_termos_sao_obrigatorios(self):
        self.percorrer_ate_revisao()
        self.escolher_documentos("identidade_ana", "comprovante_ana")
        cadastro = Cadastro.objects.get()
        cadastro.aceite_termos = False
        cadastro.save()
        resposta = self.client.post(reverse("etapa", args=[6]), {})
        self.assertContains(resposta, "marque que leu e aceita")

    def test_nao_pula_etapas(self):
        self.client.post(reverse("comecar"))
        self.assertRedirects(self.client.get(reverse("etapa", args=[6])), reverse("etapa", args=[2]))

    def test_alterar_na_revisao_volta_para_revisao(self):
        self.percorrer_ate_revisao()
        self.escolher_documentos("identidade_ana", "comprovante_ana")
        cadastro = Cadastro.objects.get()
        resposta = self.client.post(reverse("etapa", args=[4]) + "?voltar=revisao",
                                    {"origem_recursos": "heranca", "faixa_valor": cadastro.faixa_valor})
        self.assertRedirects(resposta, reverse("etapa", args=[7]))

    def test_depois_de_enviado_nao_edita_dados(self):
        self.percorrer_ate_revisao()
        self.escolher_documentos("identidade_ana", "comprovante_ana")
        self.client.post(reverse("etapa", args=[7]))
        self.assertRedirects(self.client.get(reverse("etapa", args=[2])), reverse("situacao"))
        self.client.post(reverse("etapa", args=[2]), {"nome": "Outra Pessoa", "cpf": "123.456.789-00", "data_nascimento": "1990-03-15"})
        self.assertEqual(Cadastro.objects.get().nome, "Ana Exemplo Souza")

    def test_retomar_logo_depois_de_comecar(self):
        # Regressão: o link "Continuar de onde parei" apontava para a etapa 1, que não existe.
        self.client.post(reverse("comecar"), {"perfil": "TESTE-001"})
        inicio = self.client.get(reverse("inicio"))
        self.assertContains(inicio, reverse("etapa", args=[2]))
        self.assertRedirects(self.client.get(reverse("situacao")), reverse("etapa", args=[2]))

    def test_sem_cadastro_volta_ao_inicio(self):
        self.assertRedirects(self.client.get(reverse("etapa", args=[3])), reverse("inicio"))
        self.assertRedirects(self.client.get(reverse("situacao")), reverse("inicio"))

    def test_documento_continua_pendente_se_nao_confirmado(self):
        self.percorrer_ate_revisao()
        self.escolher_documentos("identidade_ana", "comprovante_ana", confirmar=False)
        self.client.post(reverse("etapa", args=[7]))
        self.assertEqual(Cadastro.objects.get().estado, Cadastro.Estado.PENDENCIA)
        self.assertTrue(Documento.objects.filter(status=Documento.Status.AGUARDANDO_CONFIRMACAO).exists())

    def test_todas_as_telas_respondem(self):
        for nome in ["inicio", "por_que"]:
            self.assertEqual(self.client.get(reverse(nome)).status_code, 200)
        resposta = self.client.get(reverse("imagem_galeria", args=["comprovante_bruno_cortado"]))
        self.assertEqual(resposta["Content-Type"], "image/svg+xml")
        self.assertContains(resposta, "FICTÍCIO")
