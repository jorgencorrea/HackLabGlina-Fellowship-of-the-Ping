"""Gera o kit de documentos FICTÍCIOS em PNG para as pessoas baixarem e enviarem.

Cada PNG é desenhado a partir do mesmo modelo SVG da galeria e convertido
pelo Chromium. O manifesto guarda os dados impressos em cada arquivo, que
são os dados que a "leitura automática" simulada devolve.

Uso: uv run python manage.py gerar_documentos_ficticios --chromium /caminho/do/chrome
"""

import json
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.template.loader import render_to_string

from cadastro.dados import galeria
from cadastro.reconhecimento import PASTA_DO_KIT

# Nome do arquivo para baixar -> chave na galeria.
ARQUIVOS = {
    "TESTE-001_identidade_Ana.png": "identidade_ana",
    "TESTE-001_comprovante_Ana.png": "comprovante_ana",
    "TESTE-002_identidade_Bruno.png": "identidade_bruno",
    "TESTE-002_comprovante_Bruno_cortado.png": "comprovante_bruno_cortado",
    "TESTE-002_comprovante_Bruno_legivel.png": "comprovante_bruno",
    "TESTE-003_identidade_Carla.png": "identidade_carla",
    "TESTE-003_comprovante_Carla_outro_endereco.png": "comprovante_carla_outro_endereco",
    "EXTRA_identidade_borrada.png": "identidade_borrada",
    "EXTRA_comprovante_Ana_vencido.png": "comprovante_ana_antigo",
}


class Command(BaseCommand):
    help = "Gera os PNGs fictícios, o manifesto e o ZIP do kit."

    def add_arguments(self, parser):
        parser.add_argument("--chromium", default=shutil.which("chromium") or shutil.which("google-chrome"))

    def handle(self, *args, chromium, **kwargs):
        if not chromium:
            raise CommandError("Informe o caminho do Chromium com --chromium.")
        PASTA_DO_KIT.mkdir(parents=True, exist_ok=True)
        manifesto = {}
        with tempfile.TemporaryDirectory() as temporaria:
            for nome, chave in ARQUIVOS.items():
                doc = galeria.documento(chave)
                svg = Path(temporaria) / f"{chave}.svg"
                svg.write_text(render_to_string("cadastro/documento.svg", {"doc": doc}), encoding="utf-8")
                html = Path(temporaria) / f"{chave}.html"
                html.write_text(f'<html><body style="margin:0"><img src="{svg.name}" width="960" height="600"></body></html>')
                subprocess.run([chromium, "--headless", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
                                "--window-size=960,600", f"--screenshot={PASTA_DO_KIT / nome}", html.as_uri()],
                               check=True, capture_output=True)
                manifesto[nome] = {"chave_galeria": chave, "tipo": doc["tipo"], "legivel": doc["legivel"],
                                   "campos": doc["campos"], "problema": doc.get("problema", "")}
                self.stdout.write(f"  {nome}")
        (PASTA_DO_KIT / "manifesto.json").write_text(json.dumps(manifesto, ensure_ascii=False, indent=2), encoding="utf-8")
        with zipfile.ZipFile(PASTA_DO_KIT / "documentos_ficticios.zip", "w", zipfile.ZIP_DEFLATED) as pacote:
            for nome in ARQUIVOS:
                pacote.write(PASTA_DO_KIT / nome, nome)
            pacote.writestr("LEIA-ME.txt", "Documentos FICTÍCIOS para testar o protótipo do Hacklab Glina (desafio D-4).\n"
                            "Não pertencem a ninguém. Envie-os na tela de documentos do cadastro.\n")
        self.stdout.write(self.style.SUCCESS(f"Kit gerado em {PASTA_DO_KIT}"))
