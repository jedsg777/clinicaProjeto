from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect

from .models import LogAuditoria, PerfilUsuario


def obter_perfil(user):
    if not user or not user.is_authenticated:
        return None
    perfil, _ = PerfilUsuario.objects.get_or_create(
        user=user,
        defaults={'cargo': 'ADMIN' if user.is_superuser else 'RECEPCIONISTA'},
    )
    return perfil


def obter_ip(request):
    xff = request.META.get('HTTP_X_FORWARDED_FOR')
    if xff:
        return xff.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR')


def registrar_auditoria(request, acao: str, detalhes: str):
    LogAuditoria.objects.create(
        usuario=request.user if request.user.is_authenticated else None,
        acao=acao,
        detalhes=detalhes,
        ip=obter_ip(request),
    )


def admin_required(view_func):
    @login_required
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        perfil = obter_perfil(request.user)
        if not perfil or not perfil.pode_gerenciar_usuarios:
            messages.error(
                request,
                'Acesso negado: esta área é restrita a administradores da clínica.',
            )
            return redirect('painel')
        return view_func(request, *args, **kwargs)

    return _wrapped


def prontuario_required(view_func):
    @login_required
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        perfil = obter_perfil(request.user)
        if not perfil or not perfil.pode_acessar_prontuario:
            messages.error(
                request,
                'Acesso restrito (LGPD): apenas médicos, fisioterapeutas e administradores podem registrar ou editar prontuários clínicos.',
            )
            return redirect('painel')
        return view_func(request, *args, **kwargs)

    return _wrapped
