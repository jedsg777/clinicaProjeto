import re
from django.core.exceptions import ValidationError


def limpar_digitos(valor: str) -> str:
    return re.sub(r'\D', '', valor or '')


def formatar_cpf(valor: str) -> str:
    digitos = limpar_digitos(valor)
    if len(digitos) != 11:
        return valor
    return f'{digitos[:3]}.{digitos[3:6]}.{digitos[6:9]}-{digitos[9:]}'


def mascarar_cpf(valor: str) -> str:
    """Mascara CPF para conformidade LGPD em listagens: ***.456.789-**"""
    digitos = limpar_digitos(valor)
    if len(digitos) != 11:
        return '***.***.***-**'
    return f'***.{digitos[3:6]}.{digitos[6:9]}-**'


def validar_cpf(valor: str) -> None:
    """Valida CPF brasileiro (11 dígitos e dígitos verificadores)."""
    digitos = limpar_digitos(valor)
    if len(digitos) != 11:
        raise ValidationError('Informe um CPF válido com 11 dígitos.')
    if digitos == digitos[0] * 11:
        raise ValidationError('CPF inválido (sequência repetida).')

    soma1 = sum(int(digitos[i]) * (10 - i) for i in range(9))
    resto1 = (soma1 * 10) % 11
    dv1 = 0 if resto1 == 10 else resto1
    if dv1 != int(digitos[9]):
        raise ValidationError('CPF inválido: primeiro dígito verificador incorreto.')

    soma2 = sum(int(digitos[i]) * (11 - i) for i in range(10))
    resto2 = (soma2 * 10) % 11
    dv2 = 0 if resto2 == 10 else resto2
    if dv2 != int(digitos[10]):
        raise ValidationError('CPF inválido: segundo dígito verificador incorreto.')
