import logging
from datetime import timedelta

from django.conf import settings
from django.contrib import messages
from django.core.mail import send_mail
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, Q
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.cache import cache_page
from django.views.decorators.http import require_GET, require_POST

from .forms import (AcompanharForm, CadastroFornecedorForm, ContatoForm, CotacaoForm, DenunciaForm,
                    PedidoAdesaoForm, ProtocoloForm)
from .lista import MAX_QTD, ListaCotacao
from .models import (ConfiguracaoSite, Conteudo, Cotacao, Demanda, Denuncia, Documento, ImagemGaleria,
                     ItemCotacao, Licitacao, Linha, Pergunta, Produto)

log = logging.getLogger(__name__)


def _notificar(assunto, corpo):
    destino = ConfiguracaoSite.carregar().email_recebimento
    if not destino:
        return
    try:
        send_mail(assunto, corpo, settings.DEFAULT_FROM_EMAIL, [destino], fail_silently=False)
    except Exception:  # o envio de e-mail nunca deve derrubar o formulário
        log.exception("Falha ao enviar e-mail de notificação")


def _linhas():
    return Linha.objects.filter(ativo=True)


def _int(valor, padrao=1):
    try:
        return max(1, min(MAX_QTD, int(valor)))
    except (TypeError, ValueError):
        return padrao


# --------------------------------------------------------------------------- páginas
def home(request):
    return render(request, "core/home.html", {
        "linhas": _linhas().annotate(n_produtos=Count("produtos", filter=Q(produtos__ativo=True))),
        "destaques": Produto.visiveis().filter(destaque=True)[:4],
        "proximas": Licitacao.proximas()[:3],
        "atas": Licitacao.atas_abertas()[:3],
        "demandas": Demanda.abertas().filter(destaque=True)[:3],
        "conteudos": Conteudo.objects.filter(publicado=True)[:3],
        "perguntas": Pergunta.objects.filter(ativo=True, local="clientes")[:5],
    })


def sobre(request):
    return render(request, "core/sobre.html", {
        "linhas": _linhas(),
        "galeria": ImagemGaleria.objects.filter(ativo=True)[:8],
        "docs": Documento.publicos("institucional"),
    })


def linhas(request):
    return render(request, "core/linhas.html", {
        "linhas": _linhas().annotate(n_produtos=Count("produtos", filter=Q(produtos__ativo=True))),
        "perguntas": Pergunta.objects.filter(ativo=True, local="clientes")[:4],
    })


def linha(request, slug):
    ln = get_object_or_404(Linha, slug=slug, ativo=True)
    return render(request, "core/linha.html", {
        "ln": ln, "outras": _linhas().exclude(pk=ln.pk),
        "produtos": Produto.visiveis().filter(linha=ln)[:8],
        "total_produtos": Produto.visiveis().filter(linha=ln).count(),
        "perguntas": Pergunta.objects.filter(ativo=True, local="clientes")[:4],
    })


# --------------------------------------------------------------------------- catálogo e lista de cotação
def catalogo(request):
    q = request.GET.get("q", "").strip()[:80]
    sel = request.GET.get("linha", "")
    qs = Produto.visiveis()
    if sel:
        qs = qs.filter(linha__slug=sel)
    if q:
        for termo in q.split():
            qs = qs.filter(Q(nome__icontains=termo) | Q(resumo__icontains=termo) | Q(marca__icontains=termo)
                           | Q(codigo__icontains=termo) | Q(palavras_chave__icontains=termo)
                           | Q(linha__titulo__icontains=termo))
    pagina = Paginator(qs, 24).get_page(request.GET.get("p"))
    return render(request, "core/catalogo.html", {
        "pagina": pagina, "q": q, "sel": sel, "total": qs.count(),
        "linhas": _linhas().filter(tipo="produto").annotate(
            n_produtos=Count("produtos", filter=Q(produtos__ativo=True))),
    })


def produto(request, slug):
    p = get_object_or_404(Produto.visiveis(), slug=slug)
    return render(request, "core/produto.html", {
        "p": p, "na_lista": str(p.pk) in ListaCotacao(request).dados,
        "relacionados": Produto.visiveis().filter(linha=p.linha).exclude(pk=p.pk)[:4],
    })


def _voltar(request, padrao):
    nxt = request.POST.get("next") or request.META.get("HTTP_REFERER") or ""
    if nxt and url_has_allowed_host_and_scheme(nxt, {request.get_host()}, request.is_secure()):
        return nxt
    return padrao


def _quer_json(request):
    return request.headers.get("x-requested-with") == "fetch"


@require_POST
def lista_adicionar(request):
    p = get_object_or_404(Produto.visiveis(), pk=request.POST.get("produto"))
    lista = ListaCotacao(request)
    lista.adicionar(p.pk, _int(request.POST.get("qtd")))
    if _quer_json(request):
        return JsonResponse({"ok": True, "total": len(lista), "nome": p.nome})
    messages.success(request, f"“{p.nome}” entrou na sua lista de cotação.")
    return redirect(_voltar(request, reverse("core:catalogo")))


@require_POST
def lista_atualizar(request):
    lista = ListaCotacao(request)
    for chave, valor in request.POST.items():
        if chave.startswith("qtd_") and chave[4:].isdigit() and chave[4:] in lista:
            lista.adicionar(chave[4:], _int(valor), somar=False)
    if request.POST.get("remover", "").isdigit():
        lista.remover(request.POST["remover"])
    if request.POST.get("limpar"):
        lista.limpar()
    if _quer_json(request):
        return JsonResponse({"ok": True, "total": len(lista)})
    return redirect(reverse("core:cotacao") + "#lista")


def cotacao(request):
    lista = ListaCotacao(request)
    itens = lista.itens()
    if request.method == "POST":
        # quantidades editadas no passo 2 valem para a lista
        for p, _ in itens:
            if f"qtd_{p.pk}" in request.POST:
                lista.adicionar(p.pk, _int(request.POST[f"qtd_{p.pk}"]), somar=False)
        itens = lista.itens()
        form = CotacaoForm(request.POST, tem_itens=bool(itens))
        if form.is_valid():
            with transaction.atomic():
                c = form.save()
                ItemCotacao.objects.bulk_create([
                    ItemCotacao(cotacao=c, produto=p, descricao=p.nome[:200], quantidade=q, unidade=p.unidade)
                    for p, q in itens])
            lista.limpar()
            corpo_itens = "\n".join(f"- {q} {p.get_unidade_display()} · {p.nome}" for p, q in itens)
            _notificar(f"[Site] Cotação {c.protocolo}: {c.organizacao}",
                       f"{c.organizacao} ({c.get_tipo_display()}) {c.cnpj} — {c.cidade}/{c.uf}\n"
                       f"{c.responsavel} · {c.cargo}\n{c.email} · {c.telefone}\n"
                       f"Modalidade: {c.get_modalidade_display()} · Prazo: {c.get_prazo_display()}\n\n"
                       f"Itens do catálogo:\n{corpo_itens or '—'}\n\nOutros itens:\n{c.itens_livres or '—'}\n\n"
                       f"Linhas: {', '.join(x.titulo for x in c.linhas.all()) or '—'}\n\n{c.mensagem}")
            request.session["cotacao_ok"] = {"protocolo": c.protocolo, "nome": c.responsavel.split()[0],
                                             "email": c.email}
            return redirect(reverse("core:cotacao") + "?enviada=1")
        messages.error(request, "Confira os campos destacados e tente novamente.")
    else:
        inicial = {}
        ln = Linha.objects.filter(slug=request.GET.get("linha", ""), ativo=True).first()
        if ln:
            inicial["linhas"] = [ln.pk]
        if request.GET.get("modalidade") in dict(Cotacao.MODALIDADES):
            inicial["modalidade"] = request.GET["modalidade"]
        form = CotacaoForm(initial=inicial)
    enviada = request.session.pop("cotacao_ok", None) if request.GET.get("enviada") else None
    return render(request, "core/cotacao.html", {
        "form": form, "itens": itens, "enviada": enviada,
        "perguntas": Pergunta.objects.filter(ativo=True, local="clientes"),
    })


def acompanhar(request):
    form, resultado = AcompanharForm(), None
    if request.GET.get("protocolo"):
        form = AcompanharForm(request.GET)
        if form.is_valid():
            resultado = (Cotacao.objects.filter(protocolo__iexact=form.cleaned_data["protocolo"].strip(),
                                                email__iexact=form.cleaned_data["email"].strip())
                         .prefetch_related("itens").first() or "nao-encontrada")
    return render(request, "core/acompanhar.html", {"form": form, "resultado": resultado,
                                                    "etapas": ["Recebida", "Em análise", "Cotação enviada",
                                                               "Pedido aprovado"]})


# --------------------------------------------------------------------------- compras públicas
def publico(request):
    return render(request, "core/publico.html", {
        "proximas": Licitacao.proximas(),
        "atas": Licitacao.atas_abertas(),
        "historico": Licitacao.historico()[:12],
        "certidoes": Documento.publicos("habilitacao"),
        "perguntas": Pergunta.objects.filter(ativo=True, local="publico"),
    })


def licitacao(request, slug):
    lic = get_object_or_404(Licitacao.publicadas().prefetch_related("linhas"), slug=slug)
    form = PedidoAdesaoForm()
    if request.method == "POST" and lic.ata_aberta:
        form = PedidoAdesaoForm(request.POST)
        if form.is_valid():
            a = form.save(commit=False)
            a.licitacao = lic
            a.save()
            _notificar(f"[Site] Pedido de adesão: {lic.titulo}",
                       f"{a.orgao} ({a.cnpj}) — {a.cidade}/{a.uf}\n{a.responsavel} · {a.cargo}\n"
                       f"{a.email} · {a.telefone}\n\n{a.itens}")
            messages.success(request, "Pedido de adesão recebido! Enviaremos a anuência e a documentação.")
            return redirect(lic.get_absolute_url() + "#adesao")
        messages.error(request, "Confira os campos destacados.")
    return render(request, "core/licitacao.html", {
        "lic": lic, "form": form,
        "outras": Licitacao.proximas().exclude(pk=lic.pk)[:3],
    })


def _ics_texto(t):
    return (t or "").replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def licitacao_ics(request, slug):
    """Arquivo .ics para adicionar a sessão pública à agenda."""
    lic = get_object_or_404(Licitacao.publicadas(), slug=slug)
    fmt = "%Y%m%dT%H%M%SZ"
    utc = timezone.timezone.utc
    url = request.build_absolute_uri(lic.get_absolute_url())
    linhas_ics = [
        "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Opexor//Compras publicas//PT-BR", "CALSCALE:GREGORIAN",
        "BEGIN:VEVENT",
        f"UID:licitacao-{lic.pk}@{request.get_host()}",
        f"DTSTAMP:{timezone.now().astimezone(utc).strftime(fmt)}",
        f"DTSTART:{lic.inicio.astimezone(utc).strftime(fmt)}",
        f"DTEND:{(lic.inicio + timedelta(hours=2)).astimezone(utc).strftime(fmt)}",
        f"SUMMARY:{_ics_texto(f'{lic.get_modalidade_display()} {lic.numero} — {lic.orgao}'.replace('  ', ' '))}",
        f"DESCRIPTION:{_ics_texto(lic.resumo + ' — ' + url)}",
        f"LOCATION:{_ics_texto(lic.portal or f'{lic.cidade}/{lic.uf}')}",
        f"URL:{url}",
        "END:VEVENT", "END:VCALENDAR",
    ]
    resp = HttpResponse("\r\n".join(linhas_ics) + "\r\n", content_type="text/calendar; charset=utf-8")
    resp["Content-Disposition"] = f'attachment; filename="{lic.slug}.ics"'
    return resp


# --------------------------------------------------------------------------- fornecedores
def _cadastro(request, demanda=None):
    abertas = Demanda.abertas()
    if request.method == "POST":
        form = CadastroFornecedorForm(request.POST, request.FILES, demandas=abertas)
        if form.is_valid():
            c = form.save(commit=False)
            if demanda and not c.demanda:
                c.demanda = demanda
            c.save()
            form.save_m2m()
            _notificar(f"[Site] Cadastro de fornecedor: {c.razao_social}",
                       f"{c.razao_social} — {c.cnpj} — {c.get_tipo_display()}\n{c.contato} · {c.email} · "
                       f"{c.telefone}\n{c.cidade}/{c.uf} {c.site}\n"
                       f"Demanda: {c.demanda or 'Cadastro geral'}\n\n{c.mensagem}")
            messages.success(request, "Cadastro recebido! Nosso time de compras vai analisar e retornar.")
            return redirect(request.path + "#cadastro"), form
        messages.error(request, "Não foi possível enviar. Confira os campos destacados.")
    else:
        form = CadastroFornecedorForm(demandas=abertas, initial={"demanda": demanda.pk if demanda else None})
    return None, form


def fornecedores(request):
    resp, form = _cadastro(request)
    if resp:
        return resp
    abertas = Demanda.abertas()
    return render(request, "core/fornecedores.html", {
        "demandas": abertas, "form": form,
        "filtros": _linhas().filter(demandas__in=abertas).distinct(),
        "perguntas": Pergunta.objects.filter(ativo=True, local="fornecedores"),
        "docs": Documento.publicos("fornecedores"),
    })


def demanda(request, slug):
    d = get_object_or_404(Demanda.objects.select_related("linha"), slug=slug, ativo=True)
    resp, form = _cadastro(request, d)
    if resp:
        return resp
    return render(request, "core/demanda.html", {
        "d": d, "form": form, "outras": Demanda.abertas().exclude(pk=d.pk)[:3]})


# --------------------------------------------------------------------------- conteúdos e institucional
def conteudos(request):
    cat = request.GET.get("categoria", "")
    qs = Conteudo.objects.filter(publicado=True)
    if cat:
        qs = qs.filter(categoria=cat)
    pagina = Paginator(qs, 9).get_page(request.GET.get("p"))
    return render(request, "core/conteudos.html", {"pagina": pagina, "cat": cat, "categorias": Conteudo.CATEGORIAS})


def conteudo(request, slug):
    c = get_object_or_404(Conteudo, slug=slug, publicado=True)
    return render(request, "core/conteudo.html", {
        "c": c, "outros": Conteudo.objects.filter(publicado=True).exclude(pk=c.pk)[:3]})


def contato(request):
    form = ContatoForm()
    if request.method == "POST":
        form = ContatoForm(request.POST)
        if form.is_valid():
            msg = form.save()
            _notificar(f"[Site] Contato de {msg.nome}",
                       f"{msg.nome} <{msg.email}> {msg.telefone}\n\n{msg.assunto}\n\n{msg.mensagem}")
            messages.success(request, "Mensagem enviada! Nossa equipe responderá em breve.")
            return redirect("core:contato")
        messages.error(request, "Confira os campos destacados e tente novamente.")
    return render(request, "core/contato.html", {"form": form})


def etica(request):
    form, consulta, resultado = DenunciaForm(), ProtocoloForm(), None
    if request.method == "POST" and "relato" in request.POST:
        form = DenunciaForm(request.POST)
        if form.is_valid():
            d = form.save()
            _notificar("[Site] Novo relato no canal de ética", f"Protocolo {d.protocolo} — {d.get_categoria_display()}")
            request.session["protocolo"] = d.protocolo
            return redirect(reverse("core:etica") + "?enviada=1")
        messages.error(request, "Descreva o ocorrido para enviar o relato.")
    elif request.GET.get("protocolo"):
        consulta = ProtocoloForm(request.GET)
        if consulta.is_valid():
            resultado = Denuncia.objects.filter(
                protocolo__iexact=consulta.cleaned_data["protocolo"].strip()).first() or "nao-encontrado"
    protocolo = request.session.pop("protocolo", None) if request.GET.get("enviada") else None
    return render(request, "core/etica.html", {
        "form": form, "consulta": consulta, "resultado": resultado, "protocolo": protocolo,
        "docs": Documento.publicos("etica")})


def privacidade(request):
    return render(request, "core/privacidade.html")


@require_GET
@cache_page(60 * 60)
def robots(request):
    base = settings.SITE_URL or f"{request.scheme}://{request.get_host()}"
    linhas_txt = ["User-agent: *", "Disallow: /painel/", "Disallow: /canal-de-etica/?", "Disallow: /cotacao/acompanhar/",
                  "Allow: /", f"Sitemap: {base}/sitemap.xml"]
    return HttpResponse("\n".join(linhas_txt) + "\n", content_type="text/plain")


def erro_404(request, exception):
    return render(request, "404.html", status=404)
