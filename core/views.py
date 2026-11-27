import logging

from django.conf import settings
from django.contrib import messages
from django.core.mail import send_mail
from django.core.paginator import Paginator
from django.db import transaction
from django.contrib.admin.views.decorators import staff_member_required
from django.http import FileResponse, Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_GET

from .forms import (CandidaturaForm, ConsultaEticaForm, ContatoForm, CotacaoForm, DenunciaForm,
                    FornecedorForm, ItensFormSet, ProtocoloForm)
from .storage import privado
from .models import (ConfiguracaoSite, Cotacao, Denuncia, Diferencial, Documento, Etapa, Noticia,
                     Numero, Segmento, Solucao, Vaga)

log = logging.getLogger(__name__)


def _notificar(assunto, corpo):
    destino = ConfiguracaoSite.carregar().email_recebimento
    if not destino:
        return
    try:
        send_mail(assunto, corpo, settings.DEFAULT_FROM_EMAIL, [destino], fail_silently=False)
    except Exception:  # o envio de e-mail nunca deve derrubar o formulário
        log.exception("Falha ao enviar e-mail de notificação")


def _contato_post(request, redirect_to):
    form = ContatoForm(request.POST)
    if form.is_valid():
        msg = form.save()
        _notificar(f"[Site] Contato de {msg.nome}",
                   f"{msg.nome} <{msg.email}> {msg.telefone}\n{msg.empresa}\n"
                   f"{msg.get_assunto_display()}\n\n{msg.mensagem}")
        messages.success(request, "Mensagem enviada! Nossa equipe responderá em breve.")
        return redirect(redirect_to), form
    messages.error(request, "Confira os campos destacados e tente novamente.")
    return None, form


def _solucoes():
    return Solucao.objects.filter(ativo=True)


# --------------------------------------------------------------------------- páginas
def home(request):
    form = ContatoForm()
    if request.method == "POST":
        resp, form = _contato_post(request, reverse("core:home") + "#contato")
        if resp:
            return resp
    solucoes = _solucoes()
    return render(request, "core/home.html", {
        "etapas": Etapa.objects.filter(ativo=True),
        "solucoes": [s for s in solucoes if s.destaque],
        "diferenciais": Diferencial.objects.filter(ativo=True),
        "segmentos": Segmento.objects.filter(ativo=True),
        "numeros": Numero.objects.filter(ativo=True),
        "noticias": Noticia.objects.filter(publicado=True)[:3],
        "form": form,
    })


def sobre(request):
    return render(request, "core/sobre.html", {
        "etapas": Etapa.objects.filter(ativo=True),
        "diferenciais": Diferencial.objects.filter(ativo=True),
        "numeros": Numero.objects.filter(ativo=True),
        "politicas": Documento.objects.filter(ativo=True, categoria="politica"),
    })


def solucoes(request):
    todas = _solucoes()
    return render(request, "core/solucoes.html", {
        "produtos": [s for s in todas if not s.servico],
        "servicos": [s for s in todas if s.servico],
        "segmentos": Segmento.objects.filter(ativo=True),
        "catalogos": Documento.objects.filter(ativo=True, categoria="catalogo"),
    })


def solucao(request, slug):
    s = get_object_or_404(Solucao, slug=slug, ativo=True)
    base = settings.SITE_URL or f"{request.scheme}://{request.get_host()}"
    schema = {
        "@context": "https://schema.org",
        "@type": "Service",
        "name": s.titulo,
        "description": s.resumo,
        "url": base + s.get_absolute_url(),
        "provider": {"@id": f"{base}/#empresa"},
        "areaServed": {"@type": "Country", "name": "Brasil"},
        "hasOfferCatalog": {
            "@type": "OfferCatalog", "name": s.titulo,
            "itemListElement": [{"@type": "Offer", "itemOffered": {"@type": "Thing", "name": i}}
                                for i in s.lista_itens],
        },
    }
    return render(request, "core/solucao.html", {
        "s": s, "schema": schema, "outras": _solucoes().exclude(pk=s.pk)})


def setor_publico(request):
    return render(request, "core/setor_publico.html", {
        "habilitacao": Documento.objects.filter(ativo=True, categoria="habilitacao"),
        "solucoes": _solucoes(),
    })


# --------------------------------------------------------------------------- cotação
def cotacao(request):
    if request.method == "POST":
        form = CotacaoForm(request.POST, request.FILES)
        itens = ItensFormSet(request.POST, prefix="itens")
        if form.is_valid() and itens.is_valid():
            with transaction.atomic():
                c = form.save()
                itens.instance = c
                itens.save()
            linhas = "\n".join(f"- {i}" for i in c.itens.all())
            _notificar(f"[Site] Nova cotação {c.protocolo}",
                       f"{c.organizacao or c.nome} ({c.get_tipo_cliente_display()})\n"
                       f"{c.nome} <{c.email}> {c.telefone}\n\nItens:\n{linhas}\n\n{c.observacoes}")
            request.session["cotacao_ok"] = c.protocolo
            return redirect(reverse("core:cotacao_enviada"))
        messages.error(request, "Não foi possível enviar. Confira os campos destacados.")
    else:
        form = CotacaoForm(initial={"tipo_cliente": request.GET.get("tipo", "empresa")})
        itens = ItensFormSet(prefix="itens")
    return render(request, "core/cotacao.html", {
        "form": form, "itens": itens, "solucoes": _solucoes()})


def cotacao_enviada(request):
    protocolo = request.session.pop("cotacao_ok", None)
    if not protocolo:
        return redirect("core:cotacao")
    c = Cotacao.objects.filter(protocolo=protocolo).prefetch_related("itens").first()
    return render(request, "core/cotacao_enviada.html", {"c": c})


def cotacao_acompanhar(request):
    consulta, resultado = ProtocoloForm(), None
    if request.GET.get("protocolo"):
        consulta = ProtocoloForm(request.GET)
        if consulta.is_valid():
            qs = Cotacao.objects.filter(protocolo__iexact=consulta.cleaned_data["protocolo"].strip())
            email = consulta.cleaned_data.get("email")
            resultado = qs.first() or "nao-encontrado"
            # Os itens só aparecem para quem confirmar o e-mail da cotação.
            if resultado != "nao-encontrado":
                resultado.mostrar_itens = bool(email) and email.lower() == resultado.email.lower()
    return render(request, "core/cotacao_acompanhar.html", {"consulta": consulta, "resultado": resultado,
                                                            "etapas": Cotacao.ETAPAS_STATUS,
                                                            "status_nomes": dict(Cotacao.STATUS)})


# --------------------------------------------------------------------------- fornecedores
def fornecedores(request):
    if request.method == "POST":
        form = FornecedorForm(request.POST, request.FILES)
        if form.is_valid():
            f = form.save()
            _notificar(f"[Site] Novo fornecedor: {f.razao_social}",
                       f"{f.razao_social} — {f.cnpj}\n{f.contato} <{f.email}> {f.telefone}\n"
                       f"{f.cidade}/{f.uf}\nLinhas: {', '.join(str(x) for x in f.linhas.all())}")
            messages.success(request, "Cadastro recebido! Nossa equipe de suprimentos vai avaliar e retornar.")
            return redirect(reverse("core:fornecedores") + "#cadastro")
        messages.error(request, "Não foi possível enviar. Confira os campos destacados.")
    else:
        form = FornecedorForm()
    return render(request, "core/fornecedores.html", {"form": form})


# --------------------------------------------------------------------------- carreiras
def _candidatura(request, vaga=None):
    vagas = Vaga.abertas()
    if request.method == "POST":
        form = CandidaturaForm(request.POST, request.FILES, vagas=vagas)
        if form.is_valid():
            c = form.save(commit=False)
            if vaga and not c.vaga:
                c.vaga = vaga
            c.save()
            _notificar(f"[Site] Nova candidatura: {c.nome}",
                       f"{c.nome} <{c.email}> {c.telefone}\nVaga: {c.vaga or 'Banco de talentos'}\n\n{c.mensagem}")
            messages.success(request, "Candidatura enviada com sucesso! Boa sorte.")
            return redirect(request.path + "#candidatura"), form
        messages.error(request, "Não foi possível enviar. Confira os campos destacados.")
    else:
        form = CandidaturaForm(vagas=vagas, initial={"vaga": vaga.pk if vaga else None})
    return None, form


def carreiras(request):
    resp, form = _candidatura(request)
    if resp:
        return resp
    vagas = Vaga.abertas()
    return render(request, "core/carreiras.html", {
        "vagas": vagas, "areas": sorted({v.area for v in vagas if v.area}), "form": form})


def vaga(request, slug):
    v = get_object_or_404(Vaga, slug=slug, ativo=True)
    resp, form = _candidatura(request, v)
    if resp:
        return resp
    return render(request, "core/vaga.html", {"v": v, "form": form,
                                              "outras": Vaga.abertas().exclude(pk=v.pk)[:3]})


# --------------------------------------------------------------------------- notícias
def noticias(request):
    qs = Noticia.objects.filter(publicado=True)
    cat = request.GET.get("categoria", "")
    if cat:
        qs = qs.filter(categoria=cat)
    pagina = Paginator(qs, 9).get_page(request.GET.get("p"))
    return render(request, "core/noticias.html", {
        "pagina": pagina, "categorias": Noticia.CATEGORIAS, "cat": cat})


def noticia(request, slug):
    n = get_object_or_404(Noticia, slug=slug, publicado=True)
    return render(request, "core/noticia.html", {
        "n": n, "outras": Noticia.objects.filter(publicado=True).exclude(pk=n.pk)[:3]})


# --------------------------------------------------------------------------- contato / ética / LGPD
def contato(request):
    form = ContatoForm(initial={"assunto": request.GET.get("assunto", "comercial")})
    if request.method == "POST":
        resp, form = _contato_post(request, reverse("core:contato"))
        if resp:
            return resp
    return render(request, "core/contato.html", {"form": form})


def etica(request):
    form, consulta, resultado = DenunciaForm(), ConsultaEticaForm(), None
    if request.method == "POST" and "relato" in request.POST:
        form = DenunciaForm(request.POST)
        if form.is_valid():
            d = form.save()
            _notificar("[Site] Novo relato no canal de ética", f"Protocolo {d.protocolo} — {d.get_categoria_display()}")
            request.session["protocolo_etica"] = d.protocolo
            return redirect(reverse("core:etica") + "?enviada=1")
        messages.error(request, "Descreva o ocorrido para enviar o relato.")
    elif request.GET.get("protocolo"):
        consulta = ConsultaEticaForm(request.GET)
        if consulta.is_valid():
            resultado = Denuncia.objects.filter(
                protocolo__iexact=consulta.cleaned_data["protocolo"].strip()).first() or "nao-encontrado"
    protocolo = request.session.pop("protocolo_etica", None) if request.GET.get("enviada") else None
    return render(request, "core/etica.html", {
        "form": form, "consulta": consulta, "resultado": resultado, "protocolo": protocolo,
        "politicas": Documento.objects.filter(ativo=True, categoria="politica")})


def privacidade(request):
    return render(request, "core/privacidade.html")


@require_GET
def robots_txt(request):
    base = settings.SITE_URL or f"{request.scheme}://{request.get_host()}"
    linhas = [
        "User-agent: *",
        "Disallow: /painel/",
        "Disallow: /cotacao/enviada/",
        "Disallow: /cotacao/acompanhar/",
        "",
        f"Sitemap: {base}/sitemap.xml",
    ]
    return HttpResponse("\n".join(linhas), content_type="text/plain")


@staff_member_required
def arquivo_privado(request, caminho):
    """Download de anexos privados — só para a equipe logada no painel."""
    if ".." in caminho.split("/") or not privado.exists(caminho):
        raise Http404
    return FileResponse(privado.open(caminho, "rb"), as_attachment=True,
                        filename=caminho.rsplit("/", 1)[-1])


def erro_404(request, exception):
    return render(request, "404.html", status=404)


def erro_500(request):
    return render(request, "500.html", status=500)
