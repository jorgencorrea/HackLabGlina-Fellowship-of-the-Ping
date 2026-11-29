from django import forms

from .dados.cep import buscar_cep
from .dados.matriz import item
from .models import Cadastro
from .validadores import validar_cep, validar_cpf, validar_nascimento, validar_nome


def por_que(chave):
    return item(chave)["por_que"]


class DadosPessoaisForm(forms.ModelForm):
    cpf = forms.CharField(label="CPF", max_length=14, help_text=por_que("cpf"),
                          widget=forms.TextInput(attrs={"inputmode": "numeric", "autocomplete": "off",
                                                        "placeholder": "000.000.000-00"}))

    class Meta:
        model = Cadastro
        fields = ["nome", "cpf", "data_nascimento"]
        labels = {"nome": "Nome completo", "data_nascimento": "Data de nascimento"}
        help_texts = {"nome": por_que("nome"), "data_nascimento": por_que("data_nascimento")}
        widgets = {
            "nome": forms.TextInput(attrs={"autocomplete": "off"}),
            "data_nascimento": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for campo in self.fields.values():
            campo.required = True

    def clean_nome(self):
        return validar_nome(self.cleaned_data["nome"])

    def clean_cpf(self):
        return validar_cpf(self.cleaned_data["cpf"])

    def clean_data_nascimento(self):
        return validar_nascimento(self.cleaned_data["data_nascimento"])


class EnderecoForm(forms.ModelForm):
    residente_fiscal_brasil = forms.TypedChoiceField(
        label="Você declara imposto de renda no Brasil?",
        choices=[("sim", "Sim, sou residente fiscal no Brasil"), ("nao", "Não, declaro em outro país")],
        coerce=lambda valor: valor == "sim",
        widget=forms.RadioSelect, help_text=por_que("residencia_fiscal"),
    )

    class Meta:
        model = Cadastro
        fields = ["cep", "numero", "complemento", "residente_fiscal_brasil", "pais_residencia_fiscal"]
        labels = {"cep": "CEP", "numero": "Número", "complemento": "Complemento (opcional)",
                  "pais_residencia_fiscal": "Em qual país você declara imposto?"}
        help_texts = {"cep": por_que("endereco")}
        widgets = {"cep": forms.TextInput(attrs={"inputmode": "numeric", "placeholder": "99001-000"})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["cep"].required = True
        self.fields["numero"].required = True
        if self.instance.residente_fiscal_brasil is not None:
            self.initial["residente_fiscal_brasil"] = "sim" if self.instance.residente_fiscal_brasil else "nao"

    def clean_cep(self):
        return validar_cep(self.cleaned_data["cep"])

    def clean(self):
        dados = super().clean()
        if dados.get("residente_fiscal_brasil") is False and not dados.get("pais_residencia_fiscal"):
            self.add_error("pais_residencia_fiscal", "Informe o país onde você declara imposto.")
        if dados.get("residente_fiscal_brasil"):
            dados["pais_residencia_fiscal"] = ""
        return dados

    def save(self, commit=True):
        cadastro = super().save(commit=False)
        endereco = buscar_cep(cadastro.cep)
        cadastro.logradouro = endereco["logradouro"]
        cadastro.bairro = endereco["bairro"]
        cadastro.cidade = endereco["cidade"]
        cadastro.uf = endereco["uf"]
        if commit:
            cadastro.save()
        return cadastro


class OrigemForm(forms.ModelForm):
    class Meta:
        model = Cadastro
        fields = ["origem_recursos", "faixa_valor"]
        labels = {"origem_recursos": "De onde vem o dinheiro que você vai investir?",
                  "faixa_valor": "Quanto você pretende investir no primeiro ano?"}
        help_texts = {"origem_recursos": por_que("origem_recursos"),
                      "faixa_valor": "Ajuda a equipe a saber quando uma conferência extra é necessária."}
        widgets = {"origem_recursos": forms.RadioSelect, "faixa_valor": forms.RadioSelect}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for nome, campo in self.fields.items():
            campo.required = True
            # Tira a opção vazia "------" que o Django põe nos rádios.
            campo.choices = [c for c in campo.choices if c[0]]


class TermosForm(forms.Form):
    aceite = forms.BooleanField(
        label="Li o resumo acima e aceito os termos.",
        error_messages={"required": "Para continuar, marque que leu e aceita os termos."},
    )


class EscolherDocumentoForm(forms.Form):
    def __init__(self, *args, opcoes, inicial=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["modelo"] = forms.ChoiceField(
            label="Escolha um arquivo de exemplo", choices=opcoes, initial=inicial,
            widget=forms.RadioSelect,
            error_messages={"required": "Escolha um dos arquivos de exemplo."},
        )


class RecusarDocumentoForm(forms.Form):
    tipo = forms.ChoiceField(label="Documento", choices=[])
    motivo = forms.CharField(label="Motivo (a pessoa vai ler esta mensagem)", max_length=200,
                             widget=forms.TextInput(attrs={"placeholder": "Ex.: a foto está escura. Envie outra."}))

    def __init__(self, *args, tipos, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["tipo"].choices = tipos


class BuscaForm(forms.Form):
    q = forms.CharField(label="Pergunte ao cofre", max_length=200, required=False,
                        widget=forms.TextInput(attrs={"placeholder": "Ex.: qual o endereço do TESTE-001?"}))


class EnviarArquivoForm(forms.Form):
    arquivo = forms.FileField(
        label="Arquivo do seu computador ou celular",
        help_text="PNG, JPG ou PDF, até 5 MB. Use os documentos fictícios do kit.",
        widget=forms.ClearableFileInput(attrs={"accept": ".png,.jpg,.jpeg,.pdf,image/png,image/jpeg,application/pdf"}),
        error_messages={"required": "Escolha um arquivo para enviar."},
    )


class DigitarIdentidadeForm(forms.Form):
    nome = forms.CharField(label="Nome", max_length=150)
    cpf = forms.CharField(label="CPF", max_length=14)
    data_nascimento = forms.DateField(label="Data de nascimento", widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"))

    def clean_cpf(self):
        return validar_cpf(self.cleaned_data["cpf"])


class DigitarComprovanteForm(forms.Form):
    nome = forms.CharField(label="Nome no comprovante", max_length=150)
    cep = forms.CharField(label="CEP", max_length=9)
    logradouro = forms.CharField(label="Rua", max_length=150)
    numero = forms.CharField(label="Número", max_length=20)
    cidade = forms.CharField(label="Cidade", max_length=80)
    uf = forms.CharField(label="UF", max_length=2)
    data_emissao = forms.DateField(label="Data de emissão", widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"))

    def clean_cep(self):
        from .dados.cep import normalizar_cep
        cep = normalizar_cep(self.cleaned_data["cep"])
        if cep is None:
            raise forms.ValidationError("O CEP precisa ter 8 números.")
        return cep


FORMULARIOS_DE_DIGITACAO = {"identidade": DigitarIdentidadeForm, "comprovante_endereco": DigitarComprovanteForm}
