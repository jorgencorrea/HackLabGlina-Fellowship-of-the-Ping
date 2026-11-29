"""Leitura simulada de arquivos enviados, sem OCR e sem IA.

Os arquivos do kit fictício são reconhecidos pela impressão digital
(hash SHA-256) e devolvem os dados que estão impressos neles, guardados
no manifesto. Qualquer outro arquivo não é reconhecido: a pessoa digita
os dados e uma pessoa da equipe confere.
"""

import hashlib
import json
from functools import lru_cache
from pathlib import Path

PASTA_DO_KIT = Path(__file__).resolve().parent / "static" / "cadastro" / "documentos_ficticios"

# Primeiros bytes de cada formato aceito. Conferir o conteúdo, e não só a
# extensão, impede que um arquivo de outro tipo seja aceito com nome trocado.
ASSINATURAS = {
    b"\x89PNG\r\n\x1a\n": "png",
    b"\xff\xd8\xff": "jpeg",
    b"%PDF-": "pdf",
}


def formato(conteudo):
    for assinatura, nome in ASSINATURAS.items():
        if conteudo.startswith(assinatura):
            return nome
    return None


@lru_cache(maxsize=1)
def _kit_por_hash():
    manifesto_arquivo = PASTA_DO_KIT / "manifesto.json"
    if not manifesto_arquivo.exists():
        return {}
    manifesto = json.loads(manifesto_arquivo.read_text(encoding="utf-8"))
    por_hash = {}
    for nome, dados in manifesto.items():
        conteudo = (PASTA_DO_KIT / nome).read_bytes()
        por_hash[hashlib.sha256(conteudo).hexdigest()] = {"nome": nome, **dados}
    return por_hash


def reconhecer(conteudo):
    """Devolve os dados do documento do kit, ou None se o arquivo for desconhecido."""
    return _kit_por_hash().get(hashlib.sha256(conteudo).hexdigest())


def arquivos_do_kit():
    """Lista (nome do arquivo, dados) para a página de download."""
    return sorted(((d["nome"], d) for d in _kit_por_hash().values()), key=lambda par: par[0])
