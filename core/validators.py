"""Validadores de documentos brasileiros."""
from django.core.exceptions import ValidationError


def so_digitos(valor):
    return "".join(c for c in (valor or "") if c.isdigit())


def cnpj_valido(valor):
    d = so_digitos(valor)
    if len(d) != 14 or d == d[0] * 14:
        return False
    for tam in (12, 13):
        pesos = list(range(tam - 7, 1, -1)) + list(range(9, 1, -1))
        soma = sum(int(n) * p for n, p in zip(d[:tam], pesos))
        dig = 11 - soma % 11
        if int(d[tam]) != (0 if dig >= 10 else dig):
            return False
    return True


def formatar_cnpj(valor):
    d = so_digitos(valor)
    return f"{d[:2]}.{d[2:5]}.{d[5:8]}/{d[8:12]}-{d[12:]}" if len(d) == 14 else valor


def validar_cnpj(valor):
    if valor and not cnpj_valido(valor):
        raise ValidationError("CNPJ inválido. Confira os números.")
