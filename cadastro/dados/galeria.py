"""Galeria de documentos FICTÍCIOS que a demonstração oferece.

Na demo pública não há upload livre: a pessoa escolhe um destes
arquivos. Como os campos de cada arquivo são conhecidos, a "leitura
automática" é simulada, sem OCR e sem IA. As datas são relativas ao
dia de hoje, para os exemplos não vencerem durante a avaliação.
"""

from datetime import date, timedelta


def _dias_atras(dias, hoje):
    return (hoje - timedelta(days=dias)).isoformat()


def documentos(hoje=None):
    hoje = hoje or date.today()
    return {
        # --- Documentos de identidade ---
        "identidade_ana": {
            "tipo": "identidade",
            "titulo": "Identidade de Ana Exemplo Souza",
            "legivel": True,
            "campos": {"nome": "Ana Exemplo Souza", "cpf": "123.456.789-00", "data_nascimento": "1990-03-15"},
        },
        "identidade_bruno": {
            "tipo": "identidade",
            "titulo": "Identidade de Bruno Teste Lima",
            "legivel": True,
            "campos": {"nome": "Bruno Teste Lima", "cpf": "234.567.890-00", "data_nascimento": "1985-07-02"},
        },
        "identidade_carla": {
            "tipo": "identidade",
            "titulo": "Identidade de Carla Modelo Reis",
            "legivel": True,
            "campos": {"nome": "Carla Modelo Reis", "cpf": "345.678.901-00", "data_nascimento": "1972-11-20"},
        },
        "identidade_borrada": {
            "tipo": "identidade",
            "titulo": "Identidade com foto borrada",
            "legivel": False,
            "campos": {},
            "problema": "Não conseguimos ler o documento. Envie uma foto nítida do documento inteiro.",
        },
        # --- Comprovantes de endereço ---
        "comprovante_ana": {
            "tipo": "comprovante_endereco",
            "titulo": "Conta de luz de Ana (Rua das Cotas, 120)",
            "legivel": True,
            "campos": {
                "nome": "Ana Exemplo Souza", "cep": "99001-000", "logradouro": "Rua das Cotas",
                "numero": "120", "cidade": "Vila Exemplo", "uf": "SP", "data_emissao": _dias_atras(12, hoje),
            },
        },
        "comprovante_bruno": {
            "tipo": "comprovante_endereco",
            "titulo": "Conta de água de Bruno (Av. do Câmbio, 45)",
            "legivel": True,
            "campos": {
                "nome": "Bruno Teste Lima", "cep": "99002-000", "logradouro": "Avenida do Câmbio",
                "numero": "45", "cidade": "Vila Exemplo", "uf": "SP", "data_emissao": _dias_atras(20, hoje),
            },
        },
        "comprovante_bruno_cortado": {
            "tipo": "comprovante_endereco",
            "titulo": "Conta de água de Bruno (foto cortada)",
            "legivel": False,
            "campos": {"nome": "Bruno Teste Lima"},
            "problema": "Não conseguimos ler o endereço. Envie novamente o comprovante completo.",
        },
        "comprovante_carla_outro_endereco": {
            "tipo": "comprovante_endereco",
            "titulo": "Conta de telefone de Carla (Rua do Extrato, 9)",
            "legivel": True,
            "campos": {
                "nome": "Carla Modelo Reis", "cep": "99004-000", "logradouro": "Rua do Extrato",
                "numero": "9", "cidade": "Serra Teste", "uf": "MG", "data_emissao": _dias_atras(30, hoje),
            },
        },
        "comprovante_ana_antigo": {
            "tipo": "comprovante_endereco",
            "titulo": "Conta de luz de Ana emitida há 7 meses",
            "legivel": True,
            "campos": {
                "nome": "Ana Exemplo Souza", "cep": "99001-000", "logradouro": "Rua das Cotas",
                "numero": "120", "cidade": "Vila Exemplo", "uf": "SP", "data_emissao": _dias_atras(210, hoje),
            },
        },
    }


def documento(chave, hoje=None):
    return documentos(hoje)[chave]


def opcoes_por_tipo(tipo, hoje=None):
    return [(chave, doc) for chave, doc in documentos(hoje).items() if doc["tipo"] == tipo]
