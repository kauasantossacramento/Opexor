from datetime import timedelta

from django import template
from django.urls import reverse
from django.utils import timezone

from core.models import Candidatura, Cotacao, Denuncia, Documento, Fornecedor, MensagemContato

register = template.Library()


@register.inclusion_tag("admin/resumo.html")
def painel_resumo():
    hoje = timezone.localdate()
    url = lambda nome, q="": reverse(f"admin:core_{nome}_changelist") + q  # noqa: E731
    cartoes = [
        ("Cotações a responder", Cotacao.objects.filter(status__in=["recebida", "analise"]).count(),
         url("cotacao", "?status__in=recebida,analise"), "fas fa-file-invoice-dollar", "info"),
        ("Fornecedores novos", Fornecedor.objects.filter(status="novo").count(),
         url("fornecedor", "?status__exact=novo"), "fas fa-truck-loading", "primary"),
        ("Mensagens não lidas", MensagemContato.objects.filter(lida=False).count(),
         url("mensagemcontato", "?lida__exact=0"), "fas fa-envelope", "secondary"),
        ("Candidaturas novas", Candidatura.objects.filter(status="nova").count(),
         url("candidatura", "?status__exact=nova"), "fas fa-id-badge", "success"),
        ("Relatos de ética abertos", Denuncia.objects.exclude(status="concluida").count(),
         url("denuncia", "?status__exact=recebida"), "fas fa-shield-alt", "warning"),
        ("Certidões vencendo/vencidas",
         Documento.objects.filter(ativo=True, validade__lte=hoje + timedelta(days=15)).count(),
         url("documento", "?categoria__exact=habilitacao"), "fas fa-file-contract", "danger"),
    ]
    ultimas = Cotacao.objects.prefetch_related("itens")[:5]
    return {"cartoes": cartoes, "ultimas": ultimas}
