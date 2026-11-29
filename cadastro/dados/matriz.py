"""Matriz de dados e documentos do cenário FICTÍCIO.

Cada item diz por que é pedido, como é validado, quem confere
e o que a pessoa deve fazer se algo for recusado. As telas, o
checklist do analista e a página "Por que pedimos" leem daqui.
"""

SISTEMA = "Sistema (automático)"
PESSOA = "Pessoa da equipe"

MATRIZ = [
    {
        "chave": "nome",
        "item": "Nome completo",
        "tela": 2,
        "por_que": "Para que os documentos e o contrato fiquem no seu nome.",
        "obrigatorio": True,
        "validacao": "Nome e sobrenome; precisa ser igual ao do documento de identidade.",
        "quem_confere": SISTEMA,
        "motivo_recusa": "Nome diferente do documento de identidade.",
        "mensagem_reenvio": "Confira se o nome está igual ao do documento.",
    },
    {
        "chave": "cpf",
        "item": "CPF",
        "tela": 2,
        "por_que": "É o número que identifica você para fins fiscais no Brasil.",
        "obrigatorio": True,
        "validacao": "Formato e dígitos verificadores; precisa ser igual ao do documento.",
        "quem_confere": SISTEMA,
        "motivo_recusa": "CPF inválido ou diferente do documento.",
        "mensagem_reenvio": "Digite os 11 números do seu CPF.",
    },
    {
        "chave": "data_nascimento",
        "item": "Data de nascimento",
        "tela": 2,
        "por_que": "No cenário fictício, só maiores de 18 anos podem investir sozinhos.",
        "obrigatorio": True,
        "validacao": "Data real, no passado, idade a partir de 18 anos.",
        "quem_confere": SISTEMA,
        "motivo_recusa": "Data diferente do documento ou idade abaixo de 18 anos.",
        "mensagem_reenvio": "Use o formato dia/mês/ano, como 15/03/1990.",
    },
    {
        "chave": "endereco",
        "item": "Endereço (CEP e número)",
        "tela": 3,
        "por_que": "Para enviar comunicados e confirmar onde você mora.",
        "obrigatorio": True,
        "validacao": "CEP da tabela fictícia; precisa ser igual ao do comprovante.",
        "quem_confere": SISTEMA,
        "motivo_recusa": "Endereço diferente do comprovante.",
        "mensagem_reenvio": "Envie um comprovante com o endereço que você informou.",
    },
    {
        "chave": "residencia_fiscal",
        "item": "Residência fiscal",
        "tela": 3,
        "por_que": "Investir fora do país tem regras diferentes para quem declara imposto em outro país.",
        "obrigatorio": True,
        "validacao": "Residente no Brasil segue automático; outro país vai para revisão humana.",
        "quem_confere": PESSOA,
        "motivo_recusa": "Residência fiscal fora do Brasil precisa de análise.",
        "mensagem_reenvio": "Uma pessoa da equipe vai entrar em contato.",
    },
    {
        "chave": "origem_recursos",
        "item": "Origem dos recursos (declaração)",
        "tela": 4,
        "por_que": "A lei pede que a empresa saiba de onde vem o dinheiro investido, para evitar fraudes.",
        "obrigatorio": True,
        "validacao": "Declaração registrada pelo sistema; acima de R$ 200 mil vai para revisão humana (regra fictícia).",
        "quem_confere": "Sistema; acima de R$ 200 mil, pessoa da equipe",
        "motivo_recusa": "Informação incompleta.",
        "mensagem_reenvio": "Escolha a opção que melhor descreve a origem do dinheiro.",
    },
    {
        "chave": "identidade",
        "item": "Documento de identidade",
        "tela": 5,
        "por_que": "Para confirmar que você é você.",
        "obrigatorio": True,
        "validacao": "Leitura automática (simulada); nome, CPF e nascimento iguais aos da ficha.",
        "quem_confere": SISTEMA,
        "motivo_recusa": "Documento ilegível ou com dados diferentes da ficha.",
        "mensagem_reenvio": "Envie uma foto nítida do documento inteiro.",
        "validade_dias": None,
    },
    {
        "chave": "comprovante_endereco",
        "item": "Comprovante de endereço",
        "tela": 5,
        "por_que": "Para confirmar o endereço informado.",
        "obrigatorio": True,
        "validacao": "Legível, emitido há no máximo 90 dias (regra fictícia), endereço igual ao da ficha.",
        "quem_confere": SISTEMA,
        "motivo_recusa": "Ilegível, vencido ou com endereço diferente.",
        "mensagem_reenvio": "Envie novamente o comprovante completo, emitido nos últimos 90 dias.",
        "validade_dias": 90,
    },
    {
        "chave": "termos",
        "item": "Aceite dos termos",
        "tela": 6,
        "por_que": "Para registrar que você leu e entendeu o que está contratando.",
        "obrigatorio": True,
        "validacao": "Marcação de leitura e aceite, com data e hora.",
        "quem_confere": SISTEMA,
        "motivo_recusa": "Termos não aceitos.",
        "mensagem_reenvio": "Leia o resumo e marque o aceite.",
    },
]

TIPOS_DE_DOCUMENTO = {
    "identidade": "Documento de identidade",
    "comprovante_endereco": "Comprovante de endereço",
}


def item(chave):
    for linha in MATRIZ:
        if linha["chave"] == chave:
            return linha
    raise KeyError(chave)
