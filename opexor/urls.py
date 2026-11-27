import os

from django.conf import settings
from django.contrib import admin
from django.contrib.sitemaps.views import sitemap
from django.urls import include, path, re_path
from django.views.static import serve

from core.sitemaps import SITEMAPS
from core.views import arquivo_privado, robots_txt

admin.site.site_header = "Opexor — Painel"
admin.site.site_title = "Opexor"
admin.site.index_title = "Gerenciar site, cotações e fornecedores"

urlpatterns = [
    path("painel/arquivos/<path:caminho>", arquivo_privado, name="arquivo_privado"),
    path("painel/", admin.site.urls),
    path("sitemap.xml", sitemap, {"sitemaps": SITEMAPS}, name="sitemap"),
    path("robots.txt", robots_txt, name="robots"),
    path("", include("core.urls")),
]

# Arquivos enviados pelo painel (imagens, PDFs). Com Nginx/Apache, sirva /media/ direto
# e defina DJANGO_SERVE_MEDIA=false.
if settings.DEBUG or os.environ.get("DJANGO_SERVE_MEDIA", "true").lower() == "true":
    urlpatterns += [re_path(r"^media/(?P<path>.*)$", serve, {"document_root": settings.MEDIA_ROOT})]

handler404 = "core.views.erro_404"
handler500 = "core.views.erro_500"
