"""Teste rápido para saber se a pessoa entendeu o que aceitou.

O enunciado do D-4 define sucesso como terminar em até 5 minutos
e saber o que assinou. As perguntas cobrem os pontos do resumo dos termos.
"""

PERGUNTAS = [
    {
        "chave": "perda",
        "texto": "Investindo nessas cotas, você pode perder dinheiro?",
        "opcoes": [("sim", "Sim, o valor das cotas pode cair"), ("nao", "Não, o valor está garantido")],
        "correta": "sim",
        "explicacao": "O valor das cotas sobe e desce. Nenhum registro digital garante o valor.",
    },
    {
        "chave": "resgate",
        "texto": "Quando você pode pedir o resgate do dinheiro?",
        "opcoes": [("na_hora", "A qualquer momento, e o dinheiro cai na hora"),
                   ("30_dias", "A partir de 30 dias da compra, com prazo para o dinheiro cair"),
                   ("1_ano", "Só depois de 1 ano")],
        "correta": "30_dias",
        "explicacao": "O pedido pode ser feito a partir de 30 dias; depois disso ainda há um prazo de liquidação.",
    },
]


def corrigir(respostas):
    """respostas: dicionário chave -> opção escolhida. Devolve acertos e o detalhe."""
    detalhe = []
    for pergunta in PERGUNTAS:
        escolhida = respostas.get(pergunta["chave"])
        detalhe.append({"pergunta": pergunta, "escolhida": escolhida, "acertou": escolhida == pergunta["correta"]})
    return sum(d["acertou"] for d in detalhe), detalhe
