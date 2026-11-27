"""Armazenamento privado: anexos de cotações, catálogos de fornecedores e currículos.

Ficam fora de /media/ (pasta `privado/`) e só podem ser baixados por quem está logado
no painel, pela rota /painel/arquivos/<caminho>.
"""
from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.utils.deconstruct import deconstructible


@deconstructible
class PrivadoStorage(FileSystemStorage):
    def __init__(self, **kwargs):
        kwargs.setdefault("location", settings.PRIVATE_ROOT)
        kwargs.setdefault("base_url", "/painel/arquivos/")
        super().__init__(**kwargs)


privado = PrivadoStorage()
