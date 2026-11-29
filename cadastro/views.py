import secrets
from datetime import date

from django.conf import settings
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from . import busca, compreensao, conferencia, demo, reconhecimento
from .dados import galeria
from .dados.cep import buscar_cep
from .dados.matriz import MATRIZ, TIPOS_DE_DOCUMENTO
from .dados.perfis import PERFIS
from .forms import (FORMULARIOS_DE_DIGITACAO, BuscaForm, DadosPessoaisForm, EnderecoForm, EnviarArquivoForm,
                    EscolherDocumentoForm, OrigemForm, RecusarDocumentoForm, TermosForm)
from .models import Cadastro, Documento, Evento
from .validadores import validar_cep

ETAPAS = {
    1: "Início",
    2: "Seus dados",
    3: "Endereço",
    4: "Origem do dinheiro",
    5: "Documentos",
    6: "Termos",
    7: "Revisão",
    8: "Situação",
}
# Tempo estimado de cada etapa, em segundos, para a barra de progresso.
TEMPO_ESTIMADO = {1: 20, 2: 45, 3: 40, 4: 25, 5: 70, 6: 45, 7: 30, 8: 0}

FORMULARIOS = {2: DadosPessoaisForm, 3: EnderecoForm, 4: OrigemForm}

RESUMO_DOS_TERMOS = [
    "Você vai investir em cotas de uma estrutura fictícia no exterior. O valor das cotas sobe e desce, e você pode perder dinheiro.",
    "Você pode pedir o resgate a partir de 30 dias depois da compra. O dinheiro não cai na hora: há um prazo para a liquidação.",
    "Seus dados são usados só para este cadastro e para cumprir a lei. Você pode pedir para ver ou corrigir seus dados a qualquer momento.",
]


# --- Sessão e controle de acesso ---------------------------------------

def visitante(request):
    """Identificador aleatório deste navegador. Base do controle de acesso."""
    if "visitante" not in request.session:
        request.session["visitante"] = secrets.token_hex(16)
    return request.session["visitante"]


def cadastro_da_sessao(request):
    cadastro_id = request.session.get("cadastro_id")
    if not cadastro_id:
        return None
    # Filtra pelo visitante: um navegador nunca abre o cadastro de outro.
    return Cadastro.objects.filter(id=cadastro_id, visitante=visitante(request)).first()


def eh_analista(request):
    return request.session.get("papel") == "analista"


def progresso(etapa, cadastro):
    restante = sum(TEMPO_ESTIMADO[e] for e in ETAPAS if e >= etapa)
    decorrido = int((timezone.now() - cadastro.iniciado_em).total_seconds()) if cadastro else 0
    return {
        "etapa": etapa,
        "total": len(ETAPAS),
        "nome": ETAPAS[etapa],
        "percentual": round(100 * (etapa - 1) / (len(ETAPAS) - 1)),
        "minutos_restantes": max(1, round(restante / 60)) if restante else 0,
        "decorrido": decorrido,
    }


# --- Fluxo do investidor -----------------------------------------------

def inicio(request):
    visitante(request)
    return render(request, "cadastro/inicio.html", {
        "perfis": PERFIS,
        "progresso": progresso(1, None),
        "cadastro": cadastro_da_sessao(request),
        "minutos_total": round(sum(TEMPO_ESTIMADO.values()) / 60),
    })


@require_POST
def comecar(request):
    perfil = request.POST.get("perfil") or None
    if perfil and perfil not in PERFIS:
        raise Http404
    cadastro = demo.criar_cadastro(visitante(request), perfil)
    request.session["cadastro_id"] = cadastro.id
    return redirect("etapa", etapa=2)


def etapa(request, etapa):
    cadastro = cadastro_da_sessao(request)
    if cadastro is None:
        messages.info(request, "Comece escolhendo um perfil de teste ou um cadastro em branco.")
        return redirect("inicio")
    if etapa not in range(2, 8):
        raise Http404
    if cadastro.foi_enviado and not (etapa == 5 and cadastro.estado == Cadastro.Estado.PENDENCIA):
        return redirect("situacao")
    if etapa > cadastro.etapa_maxima + 1:
        return redirect("etapa", etapa=cadastro.etapa_maxima + 1)

    voltar_para_revisao = request.GET.get("voltar") == "revisao"
    contexto = {"cadastro": cadastro, "progresso": progresso(etapa, cadastro),
                "voltar_para_revisao": voltar_para_revisao}

    if etapa in FORMULARIOS:
        return _etapa_formulario(request, cadastro, etapa, contexto)
    if etapa == 5:
        return _etapa_documentos(request, cadastro, contexto)
    if etapa == 6:
        return _etapa_termos(request, cadastro, contexto)
    return _etapa_revisao(request, cadastro, contexto)


def _avancar(cadastro, etapa, voltar_para_revisao):
    if cadastro.etapa_maxima < etapa + 1:
        cadastro.etapa_maxima = etapa + 1
        cadastro.save(update_fields=["etapa_maxima", "atualizado_em"])
    if voltar_para_revisao and cadastro.etapa_maxima >= 7:
        return redirect("etapa", etapa=7)
    return redirect("etapa", etapa=etapa + 1)


def _etapa_formulario(request, cadastro, etapa, contexto):
    classe = FORMULARIOS[etapa]
    endereco, erro_cep = None, None
    if request.method == "POST" and request.POST.get("acao") == "buscar_cep":
        # Só confere o CEP e mostra a rua; não salva nem cobra os outros campos.
        form = classe(instance=cadastro, initial=request.POST.dict())
        try:
            endereco = buscar_cep(validar_cep(request.POST.get("cep", "")))
        except ValidationError as erro:
            erro_cep = erro.messages[0]
    elif request.method == "POST":
        form = classe(request.POST, instance=cadastro)
        if form.is_valid():
            form.save()
            return _avancar(cadastro, etapa, contexto["voltar_para_revisao"])
    else:
        form = classe(instance=cadastro)
    if etapa == 3 and endereco is None and cadastro.logradouro:
        endereco = {"logradouro": cadastro.logradouro, "bairro": cadastro.bairro,
                    "cidade": cadastro.cidade, "uf": cadastro.uf}
    contexto.update({"form": form, "endereco": endereco, "erro_cep": erro_cep})
    return render(request, f"cadastro/etapa_{etapa}.html", contexto)


def _etapa_documentos(request, cadastro, contexto):
    perfil = PERFIS.get(cadastro.perfil_demo, {})
    hoje = date.today()
    erros = {}
    formularios_digitacao = {}
    if request.method == "POST":
        acao = request.POST.get("acao")
        tipo = request.POST.get("tipo")
        if acao in ("ler", "confirmar", "enviar_arquivo", "digitar") and tipo not in TIPOS_DE_DOCUMENTO:
            raise Http404
        if acao == "enviar_arquivo":
            if not settings.PERMITIR_UPLOAD:
                raise Http404
            form = EnviarArquivoForm(request.POST, request.FILES)
            if form.is_valid():
                _, erro = conferencia.receber_arquivo(cadastro, tipo, form.cleaned_data["arquivo"])
                if erro is None:
                    return redirect(request.get_full_path() + f"#doc-{tipo}")
                erros[tipo] = erro
            else:
                erros[tipo] = form.errors["arquivo"][0]
        if acao == "digitar":
            documento = cadastro.documento_atual(tipo)
            if not (documento and documento.leitura_manual and documento.status == Documento.Status.AGUARDANDO_CONFIRMACAO):
                raise Http404
            form = FORMULARIOS_DE_DIGITACAO[tipo](request.POST)
            if form.is_valid():
                campos = {chave: (valor.isoformat() if hasattr(valor, "isoformat") else valor)
                          for chave, valor in form.cleaned_data.items()}
                conferencia.registrar_digitacao(documento, campos)
                return redirect(request.get_full_path() + f"#doc-{tipo}")
            formularios_digitacao[tipo] = form
        if acao == "ler":
            opcoes = [(c, d["titulo"]) for c, d in galeria.opcoes_por_tipo(tipo, hoje)]
            form = EscolherDocumentoForm(request.POST, opcoes=opcoes)
            if form.is_valid():
                conferencia.ler_documento(cadastro, tipo, form.cleaned_data["modelo"], hoje)
                return redirect(request.get_full_path() + f"#doc-{tipo}")
            erros[tipo] = form.errors["modelo"][0]
        elif acao == "confirmar":
            documento = cadastro.documento_atual(tipo)
            if documento and documento.status == Documento.Status.AGUARDANDO_CONFIRMACAO:
                conferencia.confirmar_leitura(documento)
            return redirect(request.get_full_path() + f"#doc-{tipo}")
        elif acao == "continuar":
            if cadastro.estado == Cadastro.Estado.PENDENCIA:
                # Quem voltou para anexar o que faltava já reenvia daqui.
                conferencia.enviar(cadastro)
                return redirect("situacao")
            return _avancar(cadastro, 5, contexto["voltar_para_revisao"])

    cartoes = []
    for tipo, nome in TIPOS_DE_DOCUMENTO.items():
        atual = cadastro.documento_atual(tipo)
        inicial = perfil.get("documentos", {}).get(tipo)
        digitacao = None
        if atual and atual.leitura_manual and atual.status == Documento.Status.AGUARDANDO_CONFIRMACAO:
            digitacao = formularios_digitacao.get(tipo) or FORMULARIOS_DE_DIGITACAO[tipo](initial=_dados_da_ficha(cadastro))
        cartoes.append({
            "digitacao": digitacao,
            "tipo": tipo,
            "nome": nome,
            "atual": atual,
            "opcoes": galeria.opcoes_por_tipo(tipo, hoje),
            "inicial": inicial,
            "erro": erros.get(tipo),
            "por_que": next(l["por_que"] for l in MATRIZ if l["chave"] == tipo),
        })
    contexto["permitir_upload"] = settings.PERMITIR_UPLOAD
    contexto["form_arquivo"] = EnviarArquivoForm()
    todos_lidos = all(c["atual"] and c["atual"].status == Documento.Status.LIDO for c in cartoes)
    contexto.update({"cartoes": cartoes, "todos_lidos": todos_lidos})
    return render(request, "cadastro/etapa_5.html", contexto)


def _dados_da_ficha(cadastro):
    """Sugestão inicial para a digitação; a pessoa corrige com o que está no documento."""
    return {"nome": cadastro.nome, "cpf": cadastro.cpf, "data_nascimento": cadastro.data_nascimento,
            "cep": cadastro.cep, "logradouro": cadastro.logradouro, "numero": cadastro.numero,
            "cidade": cadastro.cidade, "uf": cadastro.uf}


def _etapa_termos(request, cadastro, contexto):
    if request.method == "POST":
        form = TermosForm(request.POST)
        if form.is_valid():
            cadastro.aceite_termos = True
            cadastro.aceite_em = timezone.now()
            cadastro.save(update_fields=["aceite_termos", "aceite_em", "atualizado_em"])
            Evento.objects.create(cadastro=cadastro, autor=Evento.Autor.INVESTIDOR, texto="Aceitou os termos.")
            return _avancar(cadastro, 6, contexto["voltar_para_revisao"])
    else:
        form = TermosForm(initial={"aceite": cadastro.aceite_termos})
    contexto.update({"form": form, "resumo": RESUMO_DOS_TERMOS})
    return render(request, "cadastro/etapa_6.html", contexto)


def _etapa_revisao(request, cadastro, contexto):
    if request.method == "POST":
        conferencia.enviar(cadastro)
        cadastro.etapa_maxima = 8
        cadastro.save(update_fields=["etapa_maxima", "atualizado_em"])
        return redirect("situacao")
    documentos = [(nome, cadastro.documento_atual(tipo)) for tipo, nome in TIPOS_DE_DOCUMENTO.items()]
    contexto.update({"documentos": documentos})
    return render(request, "cadastro/etapa_7.html", contexto)


def situacao(request):
    cadastro = cadastro_da_sessao(request)
    if cadastro is None:
        return redirect("inicio")
    if not cadastro.foi_enviado:
        return redirect("etapa", etapa=cadastro.etapa_para_retomar)
    if request.method == "POST":
        acao = request.POST.get("acao")
        if acao == "reenviar" and cadastro.estado == Cadastro.Estado.PENDENCIA:
            conferencia.enviar(cadastro)
        elif acao == "compreensao" and cadastro.compreensao_acertos is None:
            acertos, _ = compreensao.corrigir(request.POST)
            cadastro.compreensao_acertos = acertos
            cadastro.save(update_fields=["compreensao_acertos", "atualizado_em"])
            Evento.objects.create(cadastro=cadastro, autor=Evento.Autor.INVESTIDOR,
                                  texto=f"Teste de compreensão: {acertos} de {len(compreensao.PERGUNTAS)} acertos.")
        return redirect("situacao")
    conferencias = conferencia.conferir(cadastro)
    return render(request, "cadastro/situacao.html", {
        "cadastro": cadastro,
        "progresso": progresso(8, cadastro),
        "automaticas": [c for c in conferencias if c.resultado == conferencia.OK],
        "pendencias": [c for c in conferencias if c.resultado == conferencia.PENDENCIA],
        "revisoes": [c for c in conferencias if c.resultado == conferencia.REVISAO],
        "resumo": RESUMO_DOS_TERMOS,
        "perguntas": compreensao.PERGUNTAS,
    })


def resultados(request):
    """Métricas agregadas dos testes, sem nenhum dado pessoal."""
    enviados = Cadastro.objects.filter(exemplo_automatico=False, enviado_em__isnull=False)
    tempos = sorted(c.segundos_ate_envio for c in enviados)
    respondidos = [c.compreensao_acertos for c in enviados if c.compreensao_acertos is not None]
    mediana = tempos[len(tempos) // 2] if tempos else None
    return render(request, "cadastro/resultados.html", {
        "total": len(tempos),
        "mediana": mediana,
        "ate_5_min": sum(1 for t in tempos if t <= 300),
        "respondidos": len(respondidos),
        "acertos": sum(respondidos),
        "perguntas_total": len(respondidos) * len(compreensao.PERGUNTAS),
        "todas_certas": sum(1 for a in respondidos if a == len(compreensao.PERGUNTAS)),
    })


@require_POST
def recomecar(request):
    request.session.pop("cadastro_id", None)
    return redirect("inicio")


def documentos_de_teste(request):
    return render(request, "cadastro/documentos_de_teste.html", {
        "arquivos": reconhecimento.arquivos_do_kit(),
        "permitir_upload": settings.PERMITIR_UPLOAD,
    })


def por_que_pedimos(request):
    return render(request, "cadastro/por_que.html", {"matriz": MATRIZ})


# --- Imagens dos documentos fictícios -----------------------------------

def imagem_galeria(request, chave):
    """Amostras públicas da galeria (todas FICTÍCIAS)."""
    try:
        modelo = galeria.documento(chave)
    except KeyError:
        raise Http404
    return render(request, "cadastro/documento.svg", {"doc": modelo}, content_type="image/svg+xml")


def imagem_documento(request, documento_id):
    """Documento enviado: só o navegador dono do cadastro pode ver."""
    documento = get_object_or_404(Documento, id=documento_id, cadastro__visitante=visitante(request))
    if documento.arquivo:
        conteudo = documento.arquivo.read()
        tipo_mime = {"png": "image/png", "jpeg": "image/jpeg", "pdf": "application/pdf"}[reconhecimento.formato(conteudo)]
        documento.arquivo.seek(0)
        return FileResponse(documento.arquivo.open("rb"), content_type=tipo_mime)
    modelo = galeria.documento(documento.modelo_galeria)
    return render(request, "cadastro/documento.svg", {"doc": modelo}, content_type="image/svg+xml")


# --- Analista ------------------------------------------------------------

@require_POST
def analista_entrar(request):
    request.session["papel"] = "analista"
    meu = visitante(request)
    if not Cadastro.objects.filter(visitante=meu).exclude(estado=Cadastro.Estado.RASCUNHO).exists():
        demo.criar_fila_do_analista(meu)
    return redirect("analista_painel")


@require_POST
def analista_sair(request):
    request.session.pop("papel", None)
    return redirect("inicio")


def _exigir_analista(request):
    if not eh_analista(request):
        raise Http404


def analista_painel(request):
    _exigir_analista(request)
    cadastros = Cadastro.objects.filter(visitante=visitante(request)).exclude(estado=Cadastro.Estado.RASCUNHO)
    form = BuscaForm(request.GET or None)
    resposta = None
    if form.is_valid() and form.cleaned_data["q"]:
        resposta = busca.responder(form.cleaned_data["q"], cadastros)
    linhas = [{"cadastro": c, "checklist": conferencia.checklist(c)} for c in cadastros]
    return render(request, "cadastro/analista_painel.html", {
        "linhas": linhas, "form": form, "resposta": resposta, "exemplos": busca.EXEMPLOS,
    })


def analista_detalhe(request, codigo):
    _exigir_analista(request)
    cadastro = get_object_or_404(Cadastro, codigo=codigo, visitante=visitante(request))
    tipos = [(t, n) for t, n in TIPOS_DE_DOCUMENTO.items() if cadastro.documento_atual(t)]
    form_recusa = RecusarDocumentoForm(tipos=tipos)
    if request.method == "POST":
        acao = request.POST.get("acao")
        if acao == "aprovar" and cadastro.estado == Cadastro.Estado.EM_ANALISE:
            conferencia.aprovar(cadastro)
            messages.success(request, "Cadastro aprovado.")
            return redirect("analista_detalhe", codigo=codigo)
        if acao == "recusar" and cadastro.estado in (Cadastro.Estado.EM_ANALISE, Cadastro.Estado.PENDENCIA):
            form_recusa = RecusarDocumentoForm(request.POST, tipos=tipos)
            if form_recusa.is_valid():
                documento = cadastro.documento_atual(form_recusa.cleaned_data["tipo"])
                conferencia.recusar_documento(documento, form_recusa.cleaned_data["motivo"])
                messages.success(request, "Documento recusado. A pessoa verá o motivo e poderá reenviar.")
                return redirect("analista_detalhe", codigo=codigo)
    conferencias = conferencia.conferir(cadastro)
    return render(request, "cadastro/analista_detalhe.html", {
        "cadastro": cadastro,
        "conferencias": conferencias,
        "parecer": conferencia.parecer(conferencias),
        "checklist": conferencia.checklist(cadastro),
        "documentos": cadastro.documentos.all(),
        "eventos": cadastro.eventos.all(),
        "form_recusa": form_recusa,
        "pode_decidir": cadastro.estado == Cadastro.Estado.EM_ANALISE,
        "pode_recusar": bool(tipos) and cadastro.estado in (Cadastro.Estado.EM_ANALISE, Cadastro.Estado.PENDENCIA),
    })


@require_POST
def ver_como_investidor(request, codigo):
    _exigir_analista(request)
    cadastro = get_object_or_404(Cadastro, codigo=codigo, visitante=visitante(request))
    request.session["cadastro_id"] = cadastro.id
    return redirect("situacao")
