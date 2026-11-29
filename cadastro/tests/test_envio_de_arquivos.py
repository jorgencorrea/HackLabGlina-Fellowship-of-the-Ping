import shutil
import tempfile
from io import StringIO

from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse

from cadastro import conferencia, reconhecimento
from cadastro.models import Cadastro, Documento

PASTA_TEMPORARIA = tempfile.mkdtemp()


def arquivo_do_kit(nome):
    conteudo = (reconhecimento.PASTA_DO_KIT / nome).read_bytes()
    return SimpleUploadedFile(nome, conteudo, content_type="image/png")


def png_desconhecido():
    return SimpleUploadedFile("foto.png", b"\x89PNG\r\n\x1a\n" + b"qualquer coisa", content_type="image/png")


@override_settings(MEDIA_ROOT=PASTA_TEMPORARIA, PERMITIR_UPLOAD=True)
class TesteEnvioDeArquivos(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(PASTA_TEMPORARIA, ignore_errors=True)

    def chegar_na_tela_de_documentos(self, perfil="TESTE-001"):
        self.client.post(reverse("comecar"), {"perfil": perfil})
        cadastro = Cadastro.objects.get()
        self.client.post(reverse("etapa", args=[2]), {"nome": cadastro.nome, "cpf": cadastro.cpf,
                                                      "data_nascimento": cadastro.data_nascimento.isoformat()})
        self.client.post(reverse("etapa", args=[3]), {"cep": cadastro.cep, "numero": cadastro.numero,
                                                      "residente_fiscal_brasil": "sim"})
        self.client.post(reverse("etapa", args=[4]), {"origem_recursos": "salario", "faixa_valor": "ate_50mil"})
        return cadastro

    def enviar(self, tipo, arquivo):
        return self.client.post(reverse("etapa", args=[5]), {"acao": "enviar_arquivo", "tipo": tipo, "arquivo": arquivo})

    def test_kit_tem_todos_os_arquivos_do_manifesto(self):
        arquivos = reconhecimento.arquivos_do_kit()
        self.assertEqual(len(arquivos), 9)
        for nome, _ in arquivos:
            self.assertEqual(reconhecimento.formato((reconhecimento.PASTA_DO_KIT / nome).read_bytes()), "png")

    def test_arquivo_do_kit_e_lido_e_confirmado(self):
        cadastro = self.chegar_na_tela_de_documentos()
        self.enviar("identidade", arquivo_do_kit("TESTE-001_identidade_Ana.png"))
        documento = cadastro.documento_atual("identidade")
        self.assertEqual(documento.status, Documento.Status.AGUARDANDO_CONFIRMACAO)
        self.assertEqual(documento.campos["nome"], "Ana Exemplo Souza")
        self.assertTrue(documento.arquivo)
        self.assertNotIn("Ana", documento.arquivo.name)  # nome salvo é aleatório
        self.assertContains(self.client.get(reverse("etapa", args=[5])), "Lemos o documento")

    def test_caminho_completo_com_arquivos_do_kit(self):
        cadastro = self.chegar_na_tela_de_documentos()
        for tipo, nome in [("identidade", "TESTE-001_identidade_Ana.png"), ("comprovante_endereco", "TESTE-001_comprovante_Ana.png")]:
            self.enviar(tipo, arquivo_do_kit(nome))
            self.client.post(reverse("etapa", args=[5]), {"acao": "confirmar", "tipo": tipo})
        self.client.post(reverse("etapa", args=[5]), {"acao": "continuar"})
        self.client.post(reverse("etapa", args=[6]), {"aceite": "on"})
        self.client.post(reverse("etapa", args=[7]))
        cadastro.refresh_from_db()
        self.assertEqual(cadastro.estado, Cadastro.Estado.EM_ANALISE)
        self.assertEqual({c.resultado for c in conferencia.conferir(cadastro)}, {conferencia.OK})

    def test_comprovante_cortado_do_kit_e_ilegivel(self):
        cadastro = self.chegar_na_tela_de_documentos("TESTE-002")
        self.enviar("comprovante_endereco", arquivo_do_kit("TESTE-002_comprovante_Bruno_cortado.png"))
        self.assertEqual(cadastro.documento_atual("comprovante_endereco").status, Documento.Status.ILEGIVEL)
        self.assertContains(self.client.get(reverse("etapa", args=[5])), "Não conseguimos ler o endereço")

    def test_tipo_trocado_e_avisado(self):
        cadastro = self.chegar_na_tela_de_documentos()
        resposta = self.enviar("identidade", arquivo_do_kit("TESTE-001_comprovante_Ana.png"))
        self.assertContains(resposta, "parece ser um comprovante de endereço")
        self.assertIsNone(cadastro.documento_atual("identidade"))

    def test_arquivo_desconhecido_pede_digitacao_e_vai_para_pessoa(self):
        cadastro = self.chegar_na_tela_de_documentos()
        self.enviar("identidade", png_desconhecido())
        tela = self.client.get(reverse("etapa", args=[5]))
        self.assertContains(tela, "Não conseguimos ler este arquivo automaticamente")
        self.assertContains(tela, 'value="Ana Exemplo Souza"')  # sugestão vinda da ficha
        # Regressão: o campo de data do navegador só aceita ano-mês-dia.
        self.assertContains(tela, 'value="1990-03-15"')
        self.client.post(reverse("etapa", args=[5]), {"acao": "digitar", "tipo": "identidade", "nome": "Ana Exemplo Souza",
                                                      "cpf": "123.456.789-00", "data_nascimento": "1990-03-15"})
        documento = cadastro.documento_atual("identidade")
        self.assertEqual(documento.status, Documento.Status.LIDO)
        self.assertTrue(documento.leitura_manual)
        self.assertEqual(conferencia.conferir_identidade(cadastro).resultado, conferencia.REVISAO)

    def test_digitacao_com_erro_mostra_mensagem(self):
        self.chegar_na_tela_de_documentos()
        self.enviar("identidade", png_desconhecido())
        resposta = self.client.post(reverse("etapa", args=[5]), {"acao": "digitar", "tipo": "identidade",
                                                                 "nome": "Ana", "cpf": "1", "data_nascimento": ""})
        self.assertContains(resposta, "11 números")

    def test_formato_e_tamanho_recusados(self):
        cadastro = self.chegar_na_tela_de_documentos()
        falso = SimpleUploadedFile("virus.png", b"MZ isto nao e imagem", content_type="image/png")
        self.assertContains(self.enviar("identidade", falso), "Formato não aceito")
        with override_settings(TAMANHO_MAXIMO_ARQUIVO=10):
            self.assertContains(self.enviar("identidade", arquivo_do_kit("TESTE-001_identidade_Ana.png")), "5 MB")
        self.assertContains(self.client.post(reverse("etapa", args=[5]), {"acao": "enviar_arquivo", "tipo": "identidade"}),
                            "Escolha um arquivo")
        self.assertIsNone(cadastro.documento_atual("identidade"))

    def test_arquivo_enviado_so_abre_para_o_dono(self):
        cadastro = self.chegar_na_tela_de_documentos()
        self.enviar("identidade", arquivo_do_kit("TESTE-001_identidade_Ana.png"))
        documento = cadastro.documento_atual("identidade")
        resposta = self.client.get(reverse("imagem_documento", args=[documento.id]))
        self.assertEqual(resposta["Content-Type"], "image/png")
        outro = self.client_class()
        self.assertEqual(outro.get(reverse("imagem_documento", args=[documento.id])).status_code, 404)

    def test_limpeza_apaga_os_arquivos_do_disco(self):
        cadastro = self.chegar_na_tela_de_documentos()
        self.enviar("identidade", arquivo_do_kit("TESTE-001_identidade_Ana.png"))
        caminho = cadastro.documento_atual("identidade").arquivo.path
        call_command("limpar_demo", horas=0, stdout=StringIO())
        self.assertFalse(Cadastro.objects.exists())
        import os
        self.assertFalse(os.path.exists(caminho))

    @override_settings(PERMITIR_UPLOAD=False)
    def test_envio_desligado(self):
        self.chegar_na_tela_de_documentos()
        self.assertNotContains(self.client.get(reverse("etapa", args=[5])), 'enctype="multipart/form-data"')
        resposta = self.enviar("identidade", arquivo_do_kit("TESTE-001_identidade_Ana.png"))
        self.assertEqual(resposta.status_code, 404)

    def test_pagina_de_download(self):
        resposta = self.client.get(reverse("documentos_de_teste"))
        self.assertContains(resposta, "documentos_ficticios.zip")
        self.assertContains(resposta, "TESTE-002_comprovante_Bruno_cortado.png")
