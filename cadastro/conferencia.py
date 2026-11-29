"""Leitura simulada de documentos e conferências automáticas.

Nada aqui usa IA ou serviço externo: os documentos vêm da galeria
fictícia, com campos conhecidos. Cada conferência diz se o sistema
resolveu sozinho ("ok"), se a pessoa precisa agir ("pendencia") ou
se uma pessoa da equipe precisa olhar ("revisao").
"""

import unicodedata
from dataclasses import dataclass
from datetime import date, timedelta

from django.conf import settings
from django.utils import timezone

from . import reconhecimento
from .dados import galeria
from .dados.matriz import TIPOS_DE_DOCUMENTO, item
from .models import Cadastro, Documento, Evento
from .validadores import CPFS_DE_DEMONSTRACAO, so_digitos

OK = "ok"
PENDENCIA = "pendencia"
REVISAO = "revisao"

DIGITADO_PELA_PESSOA = ("Arquivo não reconhecido automaticamente; os dados foram digitados por você. "
                        "Uma pessoa da equipe vai conferir com o arquivo.")


@dataclass
class Conferencia:
    item: str
    resultado: str  # OK, PENDENCIA ou REVISAO
    detalhe: str
    tipo_documento: str = ""  # preenchido quando a ação é reenviar um documento

    @property
    def automatica(self):
        return self.resultado != REVISAO


def normalizar(texto):
    """Compara textos sem diferenciar acento, maiúscula ou espaço extra."""
    sem_acento = unicodedata.normalize("NFKD", str(texto)).encode("ascii", "ignore").decode()
    return " ".join(sem_acento.lower().split())


# --- Leitura simulada ---------------------------------------------------

def registrar_documento(cadastro, tipo, *, legivel, campos, problema="", modelo_galeria="",
                        arquivo=None, leitura_manual=False):
    """Cria uma nova versão do documento; as anteriores ficam no histórico."""
    anterior = cadastro.documento_atual(tipo)
    versao = anterior.versao + 1 if anterior else 1
    if not legivel:
        status, motivo = Documento.Status.ILEGIVEL, problema
    elif leitura_manual:
        status, motivo = Documento.Status.AGUARDANDO_CONFIRMACAO, "Não reconhecemos este arquivo automaticamente."
    else:
        status, motivo = Documento.Status.AGUARDANDO_CONFIRMACAO, ""
    documento = Documento(
        cadastro=cadastro, tipo=tipo, modelo_galeria=modelo_galeria, versao=versao, status=status,
        motivo=motivo, campos=campos, leitura_manual=leitura_manual,
        nome_original=arquivo.name[:150] if arquivo else "",
    )
    if arquivo:
        documento.arquivo.save(arquivo.name, arquivo, save=False)
    documento.save()
    if leitura_manual:
        resultado = "arquivo não reconhecido; dados serão digitados"
    else:
        resultado = "legível" if legivel else "ilegível"
    origem = "arquivo enviado" if arquivo else "arquivo de exemplo"
    Evento.objects.create(
        cadastro=cadastro, autor=Evento.Autor.SISTEMA,
        texto=f"{TIPOS_DE_DOCUMENTO[tipo]} v{versao} recebido ({origem}); leitura automática (simulada): {resultado}.",
    )
    return documento


def ler_documento(cadastro, tipo, chave_galeria, hoje=None):
    """Registra um documento escolhido na galeria de exemplos."""
    modelo = galeria.documento(chave_galeria, hoje)
    if modelo["tipo"] != tipo:
        raise ValueError(f"{chave_galeria} não é do tipo {tipo}")
    return registrar_documento(cadastro, tipo, legivel=modelo["legivel"], campos=modelo["campos"],
                               problema=modelo.get("problema", ""), modelo_galeria=chave_galeria)


def receber_arquivo(cadastro, tipo, arquivo):
    """Registra um arquivo enviado. Devolve (documento, mensagem de erro)."""
    if arquivo.size > settings.TAMANHO_MAXIMO_ARQUIVO:
        return None, "O arquivo passa de 5 MB. Envie uma foto menor ou um PDF mais leve."
    conteudo = arquivo.read()
    arquivo.seek(0)
    if reconhecimento.formato(conteudo) is None:
        return None, "Formato não aceito. Envie uma imagem PNG ou JPG, ou um PDF."
    do_kit = reconhecimento.reconhecer(conteudo)
    if do_kit is None:
        return registrar_documento(cadastro, tipo, legivel=True, campos={}, arquivo=arquivo, leitura_manual=True), None
    if do_kit["tipo"] != tipo:
        return None, (f"Este arquivo parece ser um {TIPOS_DE_DOCUMENTO[do_kit['tipo']].lower()}, "
                      f"não um {TIPOS_DE_DOCUMENTO[tipo].lower()}. Confira se escolheu o arquivo certo.")
    documento = registrar_documento(cadastro, tipo, legivel=do_kit["legivel"], campos=do_kit["campos"],
                                    problema=do_kit["problema"], modelo_galeria=do_kit["chave_galeria"],
                                    arquivo=arquivo)
    return documento, None


def registrar_digitacao(documento, campos):
    """A pessoa digitou os dados de um arquivo não reconhecido."""
    documento.campos = campos
    documento.status = Documento.Status.LIDO
    documento.save(update_fields=["campos", "status"])
    Evento.objects.create(
        cadastro=documento.cadastro, autor=Evento.Autor.INVESTIDOR,
        texto=f"Digitou os dados do {TIPOS_DE_DOCUMENTO[documento.tipo].lower()} v{documento.versao}.",
    )


def confirmar_leitura(documento):
    documento.status = Documento.Status.LIDO
    documento.save(update_fields=["status"])
    Evento.objects.create(
        cadastro=documento.cadastro, autor=Evento.Autor.INVESTIDOR,
        texto=f"Confirmou os dados lidos do {TIPOS_DE_DOCUMENTO[documento.tipo].lower()} v{documento.versao}.",
    )


# --- Conferências -------------------------------------------------------

def _conferir_documento_enviado(cadastro, tipo):
    """Devolve (documento, conferência de problema) — um dos dois é None."""
    nome = TIPOS_DE_DOCUMENTO[tipo]
    documento = cadastro.documento_atual(tipo)
    if documento is None:
        return None, Conferencia(nome, PENDENCIA, "Documento ainda não enviado.", tipo)
    if documento.status in (Documento.Status.ILEGIVEL, Documento.Status.RECUSADO):
        return None, Conferencia(nome, PENDENCIA, documento.motivo, tipo)
    if documento.status == Documento.Status.AGUARDANDO_CONFIRMACAO:
        acao = "Digite os dados do documento." if documento.leitura_manual else "Confirme os dados lidos do documento."
        return None, Conferencia(nome, PENDENCIA, acao, tipo)
    return documento, None


def conferir_identidade(cadastro):
    documento, problema = _conferir_documento_enviado(cadastro, "identidade")
    if problema:
        return problema
    if documento.leitura_manual:
        return Conferencia("Documento de identidade", REVISAO, DIGITADO_PELA_PESSOA)
    campos = documento.campos
    diferencas = []
    if normalizar(campos.get("nome")) != normalizar(cadastro.nome):
        diferencas.append("nome")
    if so_digitos(campos.get("cpf", "")) != so_digitos(cadastro.cpf):
        diferencas.append("CPF")
    if campos.get("data_nascimento") != (cadastro.data_nascimento.isoformat() if cadastro.data_nascimento else None):
        diferencas.append("data de nascimento")
    if diferencas:
        return Conferencia(
            "Documento de identidade", REVISAO,
            "Diferente da ficha em: " + ", ".join(diferencas) + ". Uma pessoa da equipe vai conferir.",
        )
    return Conferencia("Documento de identidade", OK, "Nome, CPF e nascimento iguais aos da ficha.")


def conferir_base_simulada(cadastro):
    """Simula a consulta a uma base de verificação de identidade."""
    if so_digitos(cadastro.cpf) in CPFS_DE_DEMONSTRACAO:
        return Conferencia("Verificação na base (SIMULADA)", OK, "CPF encontrado na base fictícia de teste.")
    return Conferencia(
        "Verificação na base (SIMULADA)", REVISAO,
        "CPF fora da base fictícia de teste. Uma pessoa da equipe vai conferir.",
    )


def conferir_comprovante(cadastro, hoje):
    documento, problema = _conferir_documento_enviado(cadastro, "comprovante_endereco")
    if problema:
        return problema
    campos = documento.campos
    validade = item("comprovante_endereco")["validade_dias"]
    emissao = date.fromisoformat(campos["data_emissao"])
    if emissao < hoje - timedelta(days=validade):
        return Conferencia(
            "Comprovante de endereço", PENDENCIA,
            f"Comprovante emitido há mais de {validade} dias. Envie um mais recente.",
            "comprovante_endereco",
        )
    if documento.leitura_manual:
        return Conferencia("Comprovante de endereço", REVISAO, DIGITADO_PELA_PESSOA)
    diferencas = []
    if normalizar(campos.get("nome")) != normalizar(cadastro.nome):
        diferencas.append("nome")
    if campos.get("cep") != cadastro.cep or normalizar(campos.get("numero")) != normalizar(cadastro.numero):
        diferencas.append("endereço")
    if diferencas:
        return Conferencia(
            "Comprovante de endereço", REVISAO,
            "Diferente da ficha em: " + ", ".join(diferencas) + ". Uma pessoa da equipe vai conferir.",
        )
    return Conferencia("Comprovante de endereço", OK, f"Legível, emitido em {emissao:%d/%m/%Y} e com o endereço da ficha.")


def conferir_residencia_fiscal(cadastro):
    if cadastro.residente_fiscal_brasil:
        return Conferencia("Residência fiscal", OK, "Residente fiscal no Brasil.")
    return Conferencia(
        "Residência fiscal", REVISAO,
        f"Residência fiscal em {cadastro.pais_residencia_fiscal or 'outro país'}: uma pessoa da equipe vai analisar.",
    )


def conferir_origem(cadastro):
    if cadastro.faixa_valor == Cadastro.Faixa.ACIMA_200MIL:
        return Conferencia("Origem dos recursos", REVISAO, "Valor acima de R$ 200 mil: uma pessoa da equipe vai conferir.")
    return Conferencia("Origem dos recursos", OK, f"Declarada: {cadastro.get_origem_recursos_display()}.")


def conferir_termos(cadastro):
    if cadastro.aceite_termos:
        return Conferencia("Aceite dos termos", OK, f"Aceito em {timezone.localtime(cadastro.aceite_em):%d/%m/%Y %H:%M}.")
    return Conferencia("Aceite dos termos", PENDENCIA, "Os termos ainda não foram aceitos.")


def conferir(cadastro, hoje=None):
    hoje = hoje or date.today()
    return [
        conferir_identidade(cadastro),
        conferir_base_simulada(cadastro),
        conferir_comprovante(cadastro, hoje),
        conferir_residencia_fiscal(cadastro),
        conferir_origem(cadastro),
        conferir_termos(cadastro),
    ]


# --- Envio e resultado --------------------------------------------------

def enviar(cadastro, hoje=None):
    """Envia (ou reenvia) o cadastro e aplica o resultado das conferências."""
    if cadastro.estado == Cadastro.Estado.RASCUNHO:
        cadastro.enviado_em = timezone.now()
        cadastro.save(update_fields=["enviado_em"])
        cadastro.mudar_estado(Cadastro.Estado.ENVIADO, Evento.Autor.INVESTIDOR, "Cadastro enviado.")
    elif cadastro.estado == Cadastro.Estado.PENDENCIA:
        Evento.objects.create(cadastro=cadastro, autor=Evento.Autor.INVESTIDOR, texto="Pendência respondida; cadastro reenviado.")
    else:
        raise ValueError(f"Não é possível enviar um cadastro em {cadastro.estado}")

    conferencias = conferir(cadastro, hoje)
    pendentes = [c for c in conferencias if c.resultado == PENDENCIA]
    revisoes = [c for c in conferencias if c.resultado == REVISAO]
    if pendentes:
        texto = "Conferência automática: pendência em " + ", ".join(c.item.lower() for c in pendentes) + "."
        cadastro.mudar_estado(Cadastro.Estado.PENDENCIA, Evento.Autor.SISTEMA, texto)
    elif revisoes:
        texto = "Conferência automática concluída; revisão humana em " + ", ".join(c.item.lower() for c in revisoes) + "."
        cadastro.mudar_estado(Cadastro.Estado.EM_ANALISE, Evento.Autor.SISTEMA, texto)
    else:
        texto = "Conferência automática concluída sem problemas; falta a aprovação final de uma pessoa."
        cadastro.mudar_estado(Cadastro.Estado.EM_ANALISE, Evento.Autor.SISTEMA, texto)
    return conferencias


def checklist(cadastro, hoje=None):
    """Situação de cada documento para o cofre do analista."""
    hoje = hoje or date.today()
    linhas = []
    for tipo, nome in TIPOS_DE_DOCUMENTO.items():
        documento = cadastro.documento_atual(tipo)
        if documento is None:
            situacao = "Falta"
        elif documento.status == Documento.Status.ILEGIVEL:
            situacao = "Ilegível"
        elif documento.status == Documento.Status.RECUSADO:
            situacao = "Recusado"
        elif documento.status == Documento.Status.AGUARDANDO_CONFIRMACAO:
            situacao = "Aguardando confirmação"
        else:
            situacao = "OK"
            validade = item(tipo).get("validade_dias")
            emissao = documento.campos.get("data_emissao")
            if validade and emissao and date.fromisoformat(emissao) < hoje - timedelta(days=validade):
                situacao = "Vencido"
        linhas.append({"tipo": tipo, "nome": nome, "situacao": situacao, "documento": documento})
    return linhas


def parecer(conferencias):
    """Sugestão gerada por regras fixas (sem IA). A decisão é humana."""
    pendentes = [c.item for c in conferencias if c.resultado == PENDENCIA]
    revisoes = [c.item for c in conferencias if c.resultado == REVISAO]
    if pendentes:
        return "Aguardar o investidor: " + ", ".join(pendentes) + "."
    if revisoes:
        return "Conferir manualmente: " + ", ".join(revisoes) + ". O restante passou nas conferências automáticas."
    return "Todas as conferências automáticas passaram. Sugestão: aprovar."


def recusar_documento(documento, motivo):
    """O analista recusa a versão atual; a pessoa recebe uma pendência."""
    documento.status = Documento.Status.RECUSADO
    documento.motivo = motivo
    documento.save(update_fields=["status", "motivo"])
    cadastro = documento.cadastro
    nome = TIPOS_DE_DOCUMENTO[documento.tipo]
    cadastro.mudar_estado(
        Cadastro.Estado.PENDENCIA, Evento.Autor.ANALISTA,
        f"{nome} v{documento.versao} recusado: {motivo}",
    )


def aprovar(cadastro):
    if cadastro.estado != Cadastro.Estado.EM_ANALISE:
        raise ValueError("Só um cadastro em análise pode ser aprovado.")
    cadastro.mudar_estado(Cadastro.Estado.CONCLUIDO, Evento.Autor.ANALISTA, "Cadastro aprovado pela equipe.")
