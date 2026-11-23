import os
import re
from django.core.exceptions import ValidationError

EXTENSOES_PERMITIDAS = {'.pdf', '.png', '.jpg', '.jpeg', '.gif', '.webp'}
TAMANHO_MAXIMO_ANEXO = 10 * 1024 * 1024  # 10 MB


def validar_arquivo_pdf_ou_imagem(arquivo) -> None:
    """Valida extensão, tamanho (<= 10 MB) e assinatura binária de PDFs e imagens."""
    if not arquivo:
        return

    ext = os.path.splitext(arquivo.name or '')[1].lower()
    if ext not in EXTENSOES_PERMITIDAS:
        raise ValidationError(
            'Formato não permitido. Envie apenas arquivos PDF ou imagens (PNG, JPG, JPEG, GIF, WEBP).'
        )

    if arquivo.size > TAMANHO_MAXIMO_ANEXO:
        raise ValidationError('O arquivo excede o limite máximo de 10 MB.')

    pos = arquivo.tell() if hasattr(arquivo, 'tell') else 0
    try:
        cabecalho = arquivo.read(16)
    finally:
        if hasattr(arquivo, 'seek'):
            arquivo.seek(pos)

    if ext == '.pdf':
        valido = cabecalho.startswith(b'%PDF-')
    elif ext == '.png':
        valido = cabecalho.startswith(b'\x89PNG\r\n\x1a\n')
    elif ext in ('.jpg', '.jpeg'):
        valido = cabecalho.startswith(b'\xff\xd8\xff')
    elif ext == '.gif':
        valido = cabecalho.startswith((b'GIF87a', b'GIF89a'))
    elif ext == '.webp':
        valido = cabecalho.startswith(b'RIFF') and cabecalho[8:12] == b'WEBP'
    else:
        valido = False

    if not valido:
        raise ValidationError(
            'O conteúdo do arquivo não corresponde a um PDF ou imagem válida.'
        )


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
