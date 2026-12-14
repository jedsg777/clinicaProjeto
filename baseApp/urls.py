from django.urls import path

from . import views

urlpatterns = [
    # Autenticação e Manual do Usuário
    path('entrar/', views.login_view, name='login'),
    path('sair/', views.logout_view, name='logout'),
    path('manual/', views.manual_usuario_view, name='manual_usuario'),
    path('manual/pdf/', views.manual_usuario_pdf, name='manual_usuario_pdf'),

    # Painel principal
    path('', views.painel_view, name='painel'),

    # Pacientes & Prontuário Eletrônico (PEP)
    path('pacientes/', views.pacientes_lista, name='pacientes_lista'),
    path('pacientes/novo/', views.paciente_novo, name='paciente_novo'),
    path('pacientes/<int:pk>/', views.paciente_detalhe, name='paciente_detalhe'),
    path('pacientes/<int:pk>/editar/', views.paciente_editar, name='paciente_editar'),
    path(
        'pacientes/<int:pk>/clinico/',
        views.paciente_atualizar_clinico,
        name='paciente_atualizar_clinico',
    ),
    path(
        'pacientes/<int:pk>/tag-rapida/',
        views.paciente_adicionar_tag_rapida,
        name='paciente_adicionar_tag_rapida',
    ),
    path(
        'pacientes/<int:pk>/tag-remover/<int:tag_id>/',
        views.paciente_remover_tag,
        name='paciente_remover_tag',
    ),
    path(
        'pacientes/<int:paciente_pk>/prontuario/novo/',
        views.prontuario_criar,
        name='prontuario_criar',
    ),
    path(
        'pacientes/<int:pk>/anexos/novo/',
        views.paciente_anexo_criar,
        name='paciente_anexo_criar',
    ),
    path(
        'pacientes/anexos/<int:anexo_id>/arquivo/',
        views.paciente_anexo_arquivo,
        name='paciente_anexo_arquivo',
    ),
    path(
        'pacientes/anexos/<int:anexo_id>/excluir/',
        views.paciente_anexo_excluir,
        name='paciente_anexo_excluir',
    ),

    # Cronograma de Agendamentos
    path('agendamentos/', views.agendamentos_lista, name='agendamentos_lista'),
    path('agendamentos/novo/', views.agendamento_novo, name='agendamento_novo'),
    path('agendamentos/<int:pk>/editar/', views.agendamento_editar, name='agendamento_editar'),
    path('agendamentos/<int:pk>/status/', views.agendamento_status, name='agendamento_status'),

    # Central de Lembretes Automáticos
    path('lembretes/', views.lembretes_lista, name='lembretes_lista'),
    path('lembretes/gerar/', views.lembretes_gerar, name='lembretes_gerar'),
    path('lembretes/<int:pk>/disparar/', views.lembrete_disparar, name='lembrete_disparar'),

    # Catálogo Clínico (Tags, Doenças, Medicamentos)
    path('catalogo/', views.catalogo_view, name='catalogo_view'),
    path('catalogo/tags/nova/', views.tag_criar_editar, name='tag_nova'),
    path('catalogo/tags/<int:pk>/editar/', views.tag_criar_editar, name='tag_editar'),
    path('catalogo/tags/<int:pk>/excluir/', views.tag_excluir, name='tag_excluir'),
    path('catalogo/doencas/nova/', views.doenca_criar_editar, name='doenca_nova'),
    path('catalogo/doencas/<int:pk>/editar/', views.doenca_criar_editar, name='doenca_editar'),
    path('catalogo/doencas/<int:pk>/excluir/', views.doenca_excluir, name='doenca_excluir'),
    path('catalogo/medicamentos/novo/', views.medicamento_criar_editar, name='medicamento_novo'),
    path(
        'catalogo/medicamentos/<int:pk>/editar/',
        views.medicamento_criar_editar,
        name='medicamento_editar',
    ),
    path(
        'catalogo/medicamentos/<int:pk>/excluir/',
        views.medicamento_excluir,
        name='medicamento_excluir',
    ),

    # Recursos (Salas e Equipamentos)
    path('recursos/', views.recursos_view, name='recursos_view'),
    path('recursos/salas/nova/', views.sala_criar_editar, name='sala_nova'),
    path('recursos/salas/<int:pk>/editar/', views.sala_criar_editar, name='sala_editar'),
    path('recursos/equipamentos/novo/', views.equipamento_criar_editar, name='equipamento_novo'),
    path(
        'recursos/equipamentos/<int:pk>/editar/',
        views.equipamento_criar_editar,
        name='equipamento_editar',
    ),

    # Financeiro
    path('financeiro/', views.financeiro_lista, name='financeiro_lista'),
    path('financeiro/novo/', views.financeiro_novo, name='financeiro_novo'),
    path('financeiro/<int:pk>/editar/', views.financeiro_editar, name='financeiro_editar'),
    path('financeiro/<int:pk>/status/', views.financeiro_status, name='financeiro_status'),
    path('financeiro/exportar-csv/', views.financeiro_exportar_csv, name='financeiro_exportar_csv'),

    # Gestão de Usuários e Segurança LGPD (Admin)
    path('usuarios/', views.usuarios_lista, name='usuarios_lista'),
    path('usuarios/novo/', views.usuario_novo, name='usuario_novo'),
    path('usuarios/<int:pk>/editar/', views.usuario_editar, name='usuario_editar'),
    path('usuarios/<int:pk>/perfil/', views.usuario_perfil, name='usuario_perfil'),
    path(
        'usuarios/<int:pk>/anexos/novo/',
        views.usuario_anexo_criar,
        name='usuario_anexo_criar',
    ),
    path(
        'usuarios/anexos/<int:anexo_id>/arquivo/',
        views.usuario_anexo_arquivo,
        name='usuario_anexo_arquivo',
    ),
    path(
        'usuarios/anexos/<int:anexo_id>/excluir/',
        views.usuario_anexo_excluir,
        name='usuario_anexo_excluir',
    ),

    # API AJAX (busca e criação rápida para listas pesquisáveis)
    path('api/catalogo/<str:tipo>/', views.api_catalogo_buscar, name='api_catalogo_buscar'),
    path('api/catalogo/<str:tipo>/criar/', views.api_catalogo_criar, name='api_catalogo_criar'),
]
