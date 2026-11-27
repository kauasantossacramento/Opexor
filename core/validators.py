"""Validação de CNPJ — numérico e alfanumérico (IN RFB nº 2.229/2024, a partir de julho/2026).

No CNPJ alfanumérico as 12 primeiras posições podem ter letras e números; os 2 dígitos
verificadores continuam numéricos. Cada caractere vale (código ASCII − 48), então o
cálculo é o mesmo do CNPJ tradicional.
"""
import re

from django.core.exceptions import ValidationError

_LIMPA = re.compile(r"[\s./-]")
_FORMATO = re.compile(r"^[0-9A-Z]{12}[0-9]{2}$")
PESOS_1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
PESOS_2 = [6] + PESOS_1


def _dv(base, pesos):
    soma = sum((ord(c) - 48) * p for c, p in zip(base, pesos))
    resto = soma % 11
    return "0" if resto < 2 else str(11 - resto)


def normalizar_cnpj(valor):
    return _LIMPA.sub("", (valor or "").upper())


def cnpj_valido(valor):
    c = normalizar_cnpj(valor)
    if not _FORMATO.match(c) or len(set(c)) == 1:
        return False
    dv1 = _dv(c[:12], PESOS_1)
    dv2 = _dv(c[:12] + dv1, PESOS_2)
    return c[12:] == dv1 + dv2


def formatar_cnpj(valor):
    c = normalizar_cnpj(valor)
    if len(c) != 14:
        return valor
    return f"{c[:2]}.{c[2:5]}.{c[5:8]}/{c[8:12]}-{c[12:]}"


def validar_cnpj(valor):
    if valor and not cnpj_valido(valor):
        raise ValidationError("CNPJ inválido. Confira os números (aceita também o novo CNPJ alfanumérico).")
