import secrets

from django.db import models
from django.utils import timezone


class Cadastro(models.Model):
    class Estado(models.TextChoices):
        RASCUNHO = "rascunho", "Rascunho"
        ENVIADO = "enviado", "Enviado"
        EM_ANALISE = "em_analise", "Em análise"
        PENDENCIA = "pendencia", "Pendência"
        CONCLUIDO = "concluido", "Concluído"

    class Origem(models.TextChoices):
        SALARIO = "salario", "Salário ou renda do trabalho"
        INVESTIMENTOS = "investimentos", "Resgate de outros investimentos"
        VENDA_BEM = "venda_bem", "Venda de um bem (carro, imóvel)"
        HERANCA = "heranca", "Herança ou doação"
        OUTRO = "outro", "Outra origem"

    class Faixa(models.TextChoices):
        ATE_50MIL = "ate_50mil", "Até R$ 50 mil"
        DE_50_A_200MIL = "50_200mil", "De R$ 50 mil a R$ 200 mil"
        ACIMA_200MIL = "acima_200mil", "Acima de R$ 200 mil"

    codigo = models.CharField(max_length=20, unique=True)
    # Identifica o navegador que criou o cadastro; é a base do controle de acesso.
    visitante = models.CharField(max_length=64, db_index=True)
    perfil_demo = models.CharField(max_length=20, blank=True)
    # Exemplos criados para o painel do analista; ficam fora das métricas.
    exemplo_automatico = models.BooleanField(default=False)
    estado = models.CharField(max_length=20, choices=Estado.choices, default=Estado.RASCUNHO)
    etapa_maxima = models.PositiveSmallIntegerField(default=1)

    nome = models.CharField(max_length=150, blank=True)
    cpf = models.CharField(max_length=14, blank=True)
    data_nascimento = models.DateField(null=True, blank=True)

    cep = models.CharField(max_length=9, blank=True)
    logradouro = models.CharField(max_length=150, blank=True)
    numero = models.CharField(max_length=20, blank=True)
    complemento = models.CharField(max_length=60, blank=True)
    bairro = models.CharField(max_length=80, blank=True)
    cidade = models.CharField(max_length=80, blank=True)
    uf = models.CharField(max_length=2, blank=True)
    residente_fiscal_brasil = models.BooleanField(null=True)
    pais_residencia_fiscal = models.CharField(max_length=60, blank=True)

    origem_recursos = models.CharField(max_length=20, choices=Origem.choices, blank=True)
    faixa_valor = models.CharField(max_length=20, choices=Faixa.choices, blank=True)

    aceite_termos = models.BooleanField(default=False)
    aceite_em = models.DateTimeField(null=True, blank=True)

    # Teste rápido depois do envio: quantas das perguntas a pessoa acertou.
    compreensao_acertos = models.PositiveSmallIntegerField(null=True, blank=True)

    iniciado_em = models.DateTimeField(default=timezone.now)
    enviado_em = models.DateTimeField(null=True, blank=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-iniciado_em"]

    def __str__(self):
        return f"{self.codigo} ({self.get_estado_display()})"

    @staticmethod
    def novo_codigo(prefixo="CAD"):
        return f"{prefixo}-{secrets.token_hex(3).upper()}"

    @property
    def foi_enviado(self):
        return self.estado != self.Estado.RASCUNHO

    @property
    def etapa_para_retomar(self):
        """Primeira etapa de formulário ainda não concluída (as telas vão de 2 a 7)."""
        return max(2, min(self.etapa_maxima, 7))

    @property
    def segundos_ate_envio(self):
        if not self.enviado_em:
            return None
        return int((self.enviado_em - self.iniciado_em).total_seconds())

    def documento_atual(self, tipo):
        """Última versão enviada de um tipo de documento."""
        return self.documentos.filter(tipo=tipo).order_by("-versao").first()

    def mudar_estado(self, novo, autor, texto):
        anterior = self.estado
        self.estado = novo
        self.save(update_fields=["estado", "atualizado_em"])
        Evento.objects.create(
            cadastro=self, autor=autor, texto=texto,
            estado_anterior=anterior, estado_novo=novo,
        )


def caminho_do_arquivo(documento, nome_original):
    # Nome aleatório: o nome original pode conter dados pessoais.
    extensao = nome_original.rsplit(".", 1)[-1].lower() if "." in nome_original else "bin"
    return f"documentos/{documento.cadastro.codigo}/{secrets.token_hex(8)}.{extensao}"


class Documento(models.Model):
    class Status(models.TextChoices):
        AGUARDANDO_CONFIRMACAO = "aguardando", "Aguardando confirmação"
        LIDO = "lido", "Lido e confirmado"
        ILEGIVEL = "ilegivel", "Ilegível"
        RECUSADO = "recusado", "Recusado pela equipe"

    cadastro = models.ForeignKey(Cadastro, on_delete=models.CASCADE, related_name="documentos")
    tipo = models.CharField(max_length=30)
    # Preenchido quando o documento veio da galeria ou foi reconhecido no kit.
    modelo_galeria = models.CharField(max_length=60, blank=True)
    arquivo = models.FileField(upload_to=caminho_do_arquivo, blank=True)
    nome_original = models.CharField(max_length=150, blank=True)
    # Arquivo não reconhecido: a pessoa digitou os dados e uma pessoa da equipe confere.
    leitura_manual = models.BooleanField(default=False)
    versao = models.PositiveSmallIntegerField()
    status = models.CharField(max_length=20, choices=Status.choices)
    motivo = models.CharField(max_length=200, blank=True)
    campos = models.JSONField(default=dict, blank=True)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["tipo", "-versao"]
        constraints = [
            models.UniqueConstraint(fields=["cadastro", "tipo", "versao"], name="versao_unica_por_tipo"),
        ]

    def __str__(self):
        return f"{self.cadastro.codigo} {self.tipo} v{self.versao}"

    @property
    def eh_pdf(self):
        return self.arquivo.name.endswith(".pdf")


class Evento(models.Model):
    class Autor(models.TextChoices):
        INVESTIDOR = "investidor", "Investidor"
        SISTEMA = "sistema", "Sistema"
        ANALISTA = "analista", "Analista"

    cadastro = models.ForeignKey(Cadastro, on_delete=models.CASCADE, related_name="eventos")
    criado_em = models.DateTimeField(auto_now_add=True)
    autor = models.CharField(max_length=20, choices=Autor.choices)
    texto = models.CharField(max_length=300)
    estado_anterior = models.CharField(max_length=20, blank=True)
    estado_novo = models.CharField(max_length=20, blank=True)

    class Meta:
        ordering = ["criado_em", "id"]
