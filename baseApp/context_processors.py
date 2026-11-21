from .security import obter_perfil


def medflow_context(request):
    perfil = obter_perfil(request.user) if request.user.is_authenticated else None
    return {
        'perfil_usuario': perfil,
    }
