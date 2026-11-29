from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from cadastro.models import Cadastro, Documento


class Command(BaseCommand):
    help = "Apaga cadastros de demonstração com mais de 24 horas (a demo é pública)."

    def add_arguments(self, parser):
        parser.add_argument("--horas", type=int, default=24)

    def handle(self, *args, horas, **kwargs):
        limite = timezone.now() - timedelta(hours=horas)
        antigos = Cadastro.objects.filter(iniciado_em__lt=limite)
        # Apagar o registro não apaga o arquivo do disco; por isso, primeiro os arquivos.
        for documento in Documento.objects.filter(cadastro__in=antigos).exclude(arquivo=""):
            documento.arquivo.delete(save=False)
        apagados, _ = antigos.delete()
        self.stdout.write(f"{apagados} registros apagados (cadastros, documentos e eventos).")
