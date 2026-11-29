"""Tabela de CEPs FICTÍCIOS. Não consulta nenhum serviço externo."""

CEPS = {
    "99001-000": {"logradouro": "Rua das Cotas", "bairro": "Horizonte", "cidade": "Vila Exemplo", "uf": "SP"},
    "99002-000": {"logradouro": "Avenida do Câmbio", "bairro": "Centro", "cidade": "Vila Exemplo", "uf": "SP"},
    "99003-000": {"logradouro": "Travessa da Carteira", "bairro": "Jardim Registro", "cidade": "Porto Fictício", "uf": "RJ"},
    "99004-000": {"logradouro": "Rua do Extrato", "bairro": "Bela Vista", "cidade": "Serra Teste", "uf": "MG"},
    "99005-000": {"logradouro": "Alameda da Cota", "bairro": "Lago Azul", "cidade": "Porto Fictício", "uf": "RJ"},
}


def normalizar_cep(texto):
    """Devolve o CEP no formato 00000-000, ou None se não tiver 8 dígitos."""
    digitos = "".join(c for c in str(texto) if c.isdigit())
    if len(digitos) != 8:
        return None
    return f"{digitos[:5]}-{digitos[5:]}"


def buscar_cep(texto):
    cep = normalizar_cep(texto)
    if cep is None:
        return None
    return CEPS.get(cep)
