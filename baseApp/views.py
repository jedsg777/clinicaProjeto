import csv
from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db.models import Count, Q
from django.http import FileResponse, Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_POST

from .financeiro_stats import (
    calcular_estatisticas_financeiras,
    filtrar_lancamentos_financeiros,
)

from .forms import (
    AgendamentoForm,
    AnexoPacienteForm,
    AnexoUsuarioForm,
    DoencaForm,
    EquipamentoForm,
    LancamentoFinanceiroForm,
    LoginForm,
    MedicamentoForm,
    PacienteForm,
    PacientePerfilClinicoForm,
    RegistroProntuarioForm,
    SalaForm,
    TagForm,
    UsuarioCreateForm,
    UsuarioEditForm,
)
from .models import (
    Agendamento,
    AnexoPaciente,
    AnexoUsuario,
    Doenca,
    Equipamento,
    LancamentoFinanceiro,
    Lembrete,
    LogAuditoria,
    Medicamento,
    Paciente,
    Sala,
    Tag,
)
from .security import (
    admin_required,
    obter_perfil,
    prontuario_required,
    registrar_auditoria,
)


# ---------------------------------------------------------------------------
# Autenticação
# ---------------------------------------------------------------------------

@ensure_csrf_cookie
def login_view(request):
    if request.user.is_authenticated:
        return redirect('painel')
    form = LoginForm(request, data=request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.get_user()
        login(request, user)
        obter_perfil(user)
        registrar_auditoria(request, 'LOGIN', f'Usuário {user.username} autenticou no MedFlow.')
        messages.success(request, f'Bem-vindo(a), {user.get_full_name() or user.username}!')
        next_url = request.POST.get('next') or request.GET.get('next') or 'painel'
        return redirect(next_url)
    return render(request, 'auth/login.html', {'form': form})


@login_required
@require_POST
def logout_view(request):
    registrar_auditoria(request, 'LOGOUT', f'Usuário {request.user.username} encerrou sessão.')
    logout(request)
    messages.info(request, 'Sessão encerrada com segurança.')
    return redirect('login')


def manual_usuario_view(request):
    """Serve o Manual do Usuário ilustrado diretamente no servidor do MedFlow."""
    return render(request, 'manual/usuario.html', {'nav_ativo': 'manual'})


def manual_usuario_pdf(request):
    """Disponibiliza a versão em PDF do Manual do Usuário para visualização ou impressão."""
    pdf_path = settings.BASE_DIR / 'docs' / 'manual_usuario_medflow.pdf'
    if not pdf_path.is_file():
        raise Http404('Manual em PDF não encontrado.')
    download = request.GET.get('download') == '1'
    return FileResponse(
        pdf_path.open('rb'),
        as_attachment=download,
        filename='manual_usuario_medflow.pdf',
        content_type='application/pdf',
    )


# ---------------------------------------------------------------------------
# Painel de Atendimento (Figura 1)
# ---------------------------------------------------------------------------

@login_required
def painel_view(request):
    hoje = timezone.localdate()
    consultas_hoje_qs = (
        Agendamento.objects.select_related('paciente', 'profissional', 'sala')
        .filter(data_hora__date=hoje)
        .exclude(status='CANCELADO')
        .order_by('data_hora')
    )
    total_pacientes = Paciente.objects.filter(ativo=True).count()
    total_consultas_hoje = consultas_hoje_qs.count()
    total_confirmadas_hoje = consultas_hoje_qs.filter(status='CONFIRMADO').count()
    total_lembretes_pendentes = Lembrete.objects.filter(status='PENDENTE').count()

    pacientes_recentes = (
        Paciente.objects.filter(ativo=True)
        .prefetch_related('tags', 'doencas')
        .order_by('-criado_em')[:5]
    )

    context = {
        'nav_ativo': 'painel',
        'total_pacientes': total_pacientes,
        'total_consultas_hoje': total_consultas_hoje,
        'total_confirmadas_hoje': total_confirmadas_hoje,
        'total_lembretes_pendentes': total_lembretes_pendentes,
        'consultas_hoje': consultas_hoje_qs[:8],
        'pacientes_recentes': pacientes_recentes,
        'hoje': hoje,
    }
    return render(request, 'painel.html', context)


# ---------------------------------------------------------------------------
# Gestão de Pacientes (Figura 2) + Descrição / Tags / Prontuário
# ---------------------------------------------------------------------------

@login_required
def pacientes_lista(request):
    q = (request.GET.get('q') or '').strip()
    tag_id = request.GET.get('tag') or ''
    doenca_id = request.GET.get('doenca') or ''

    pacientes = (
        Paciente.objects.filter(ativo=True)
        .prefetch_related('tags', 'doencas', 'medicamentos_continuos')
        .annotate(num_consultas=Count('agendamentos', distinct=True))
    )

    if q:
        pacientes = pacientes.filter(
            Q(nome_completo__icontains=q)
            | Q(cpf__icontains=q)
            | Q(email__icontains=q)
            | Q(telefone__icontains=q)
            | Q(descricao__icontains=q)
            | Q(tags__nome__icontains=q)
            | Q(doencas__nome__icontains=q)
        ).distinct()

    if tag_id.isdigit():
        pacientes = pacientes.filter(tags__id=int(tag_id)).distinct()
    if doenca_id.isdigit():
        pacientes = pacientes.filter(doencas__id=int(doenca_id)).distinct()

    context = {
        'nav_ativo': 'pacientes',
        'pacientes': pacientes,
        'tags': Tag.objects.all(),
        'doencas': Doenca.objects.all(),
        'q': q,
        'tag_selecionada': tag_id,
        'doenca_selecionada': doenca_id,
    }
    return render(request, 'pacientes/lista.html', context)


@login_required
def paciente_novo(request):
    form = PacienteForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        paciente = form.save()
        registrar_auditoria(
            request,
            'CRIOU_PACIENTE',
            f'Paciente {paciente.nome_completo} (CPF {paciente.cpf_mascarado}) cadastrado.',
        )
        messages.success(request, f'Paciente "{paciente.nome_completo}" cadastrado com sucesso.')
        return redirect('paciente_detalhe', pk=paciente.pk)
    return render(
        request,
        'pacientes/form.html',
        {'nav_ativo': 'pacientes', 'form': form, 'titulo': 'Cadastrar Novo Paciente'},
    )


@login_required
def paciente_detalhe(request, pk):
    paciente = get_object_or_404(
        Paciente.objects.prefetch_related('tags', 'doencas', 'medicamentos_continuos'),
        pk=pk,
    )
    perfil = obter_perfil(request.user)
    mostrar_cpf = request.GET.get('ver_cpf') == '1'
    if mostrar_cpf:
        registrar_auditoria(
            request,
            'VISUALIZOU_CPF',
            f'Acesso ao CPF completo do paciente {paciente.nome_completo} (ID {paciente.pk}).',
        )

    form_clinico = PacientePerfilClinicoForm(instance=paciente)
    form_prontuario = RegistroProntuarioForm() if perfil.pode_acessar_prontuario else None
    form_tag_rapida = TagForm()
    form_anexo = AnexoPacienteForm()

    agendamentos = paciente.agendamentos.select_related('profissional', 'sala').order_by('-data_hora')
    anexos = paciente.anexos.select_related('enviado_por').all()
    prontuarios = (
        paciente.prontuarios.select_related('profissional', 'agendamento')
        .prefetch_related('doencas_diagnosticadas', 'medicamentos_prescritos')
        .order_by('-criado_em')
        if perfil.pode_acessar_prontuario
        else []
    )

    context = {
        'nav_ativo': 'pacientes',
        'paciente': paciente,
        'mostrar_cpf': mostrar_cpf,
        'form_clinico': form_clinico,
        'form_prontuario': form_prontuario,
        'form_tag_rapida': form_tag_rapida,
        'form_anexo': form_anexo,
        'anexos': anexos,
        'agendamentos': agendamentos,
        'prontuarios': prontuarios,
    }
    return render(request, 'pacientes/detalhe.html', context)


@login_required
def paciente_editar(request, pk):
    paciente = get_object_or_404(Paciente, pk=pk)
    form = PacienteForm(request.POST or None, instance=paciente)
    if request.method == 'POST' and form.is_valid():
        paciente = form.save()
        registrar_auditoria(
            request,
            'EDITOU_PACIENTE',
            f'Dados cadastrais do paciente {paciente.nome_completo} atualizados.',
        )
        messages.success(request, 'Cadastro do paciente atualizado com sucesso.')
        return redirect('paciente_detalhe', pk=paciente.pk)
    return render(
        request,
        'pacientes/form.html',
        {
            'nav_ativo': 'pacientes',
            'form': form,
            'paciente': paciente,
            'titulo': f'Editar Paciente — {paciente.nome_completo}',
        },
    )


@login_required
@require_POST
def paciente_atualizar_clinico(request, pk):
    """Atualiza descrição, alergias, tags (ex: Hipertenso), doenças e medicamentos direto no perfil."""
    paciente = get_object_or_404(Paciente, pk=pk)
    form = PacientePerfilClinicoForm(request.POST, instance=paciente)
    if form.is_valid():
        form.save()
        registrar_auditoria(
            request,
            'EDITOU_PERFIL_CLINICO',
            f'Descrição, tags ou comorbidades do paciente {paciente.nome_completo} atualizadas.',
        )
        messages.success(request, 'Descrição clínica, tags e comorbidades atualizadas.')
    else:
        messages.error(request, 'Não foi possível atualizar o perfil clínico. Verifique os campos.')
    return redirect('paciente_detalhe', pk=paciente.pk)


@login_required
@require_POST
def paciente_adicionar_tag_rapida(request, pk):
    """Cria uma nova tag (ou reutiliza existente) e vincula imediatamente ao paciente."""
    paciente = get_object_or_404(Paciente, pk=pk)
    nome = (request.POST.get('nome') or '').strip()
    cor = request.POST.get('cor') or 'amber'
    descricao = (request.POST.get('descricao') or '').strip()
    if not nome:
        messages.error(request, 'Informe o nome da tag (ex: Hipertenso).')
        return redirect('paciente_detalhe', pk=paciente.pk)

    tag, criada = Tag.objects.get_or_create(
        nome__iexact=nome,
        defaults={'nome': nome, 'cor': cor, 'descricao': descricao},
    )
    paciente.tags.add(tag)
    registrar_auditoria(
        request,
        'VINCULOU_TAG',
        f'Tag "{tag.nome}" vinculada ao paciente {paciente.nome_completo}.',
    )
    if criada:
        messages.success(request, f'Nova tag "{tag.nome}" criada e aplicada ao paciente.')
    else:
        messages.success(request, f'Tag "{tag.nome}" aplicada ao paciente.')
    return redirect('paciente_detalhe', pk=paciente.pk)


@login_required
@require_POST
def paciente_remover_tag(request, pk, tag_id):
    paciente = get_object_or_404(Paciente, pk=pk)
    tag = get_object_or_404(Tag, pk=tag_id)
    paciente.tags.remove(tag)
    messages.info(request, f'Tag "{tag.nome}" removida do paciente.')
    return redirect('paciente_detalhe', pk=paciente.pk)


@prontuario_required
@require_POST
def prontuario_criar(request, paciente_pk):
    paciente = get_object_or_404(Paciente, pk=paciente_pk)
    form = RegistroProntuarioForm(request.POST)
    agendamento_id = request.POST.get('agendamento_id')
    if form.is_valid():
        registro = form.save(commit=False)
        registro.paciente = paciente
        registro.profissional = request.user
        if agendamento_id and agendamento_id.isdigit():
            registro.agendamento = Agendamento.objects.filter(
                pk=int(agendamento_id), paciente=paciente
            ).first()
        registro.save()
        form.save_m2m()

        # Sincroniza doenças diagnosticadas com a ficha do paciente
        for doenca in registro.doencas_diagnosticadas.all():
            paciente.doencas.add(doenca)

        registrar_auditoria(
            request,
            'CRIOU_PRONTUARIO',
            f'Novo registro ({registro.get_tipo_display()}) no PEP de {paciente.nome_completo}.',
        )
        messages.success(request, 'Registro adicionado ao Prontuário Eletrônico com sucesso.')
    else:
        messages.error(request, 'Verifique os campos obrigatórios do prontuário.')

    redirect_to = request.POST.get('next')
    if redirect_to:
        return redirect(redirect_to)
    return redirect('paciente_detalhe', pk=paciente.pk)


# ---------------------------------------------------------------------------
# Cronograma de Agendamentos (Figuras 3 e 5)
# ---------------------------------------------------------------------------

@login_required
def agendamentos_lista(request):
    hoje = timezone.localdate()
    periodo = request.GET.get('periodo') or 'todas'
    status = request.GET.get('status') or ''
    q = (request.GET.get('q') or '').strip()

    agendamentos = Agendamento.objects.select_related(
        'paciente', 'profissional', 'sala', 'equipamento'
    ).prefetch_related('paciente__tags', 'paciente__doencas')

    if periodo == 'hoje':
        agendamentos = agendamentos.filter(data_hora__date=hoje)
    elif periodo == 'amanha':
        agendamentos = agendamentos.filter(data_hora__date=hoje + timedelta(days=1))
    elif periodo == '7dias':
        agendamentos = agendamentos.filter(
            data_hora__date__gte=hoje, data_hora__date__lte=hoje + timedelta(days=7)
        )
    elif periodo == 'futuras':
        agendamentos = agendamentos.filter(data_hora__date__gte=hoje)

    if status:
        agendamentos = agendamentos.filter(status=status)
    if q:
        agendamentos = agendamentos.filter(
            Q(paciente__nome_completo__icontains=q)
            | Q(profissional__first_name__icontains=q)
            | Q(profissional__last_name__icontains=q)
            | Q(especialidade_motivo__icontains=q)
            | Q(observacoes_queixas__icontains=q)
        )

    hoje_qs = Agendamento.objects.filter(data_hora__date=hoje)
    context = {
        'nav_ativo': 'agendamentos',
        'agendamentos': agendamentos.order_by('data_hora'),
        'periodo': periodo,
        'status': status,
        'q': q,
        'kpi_total_hoje': hoje_qs.exclude(status='CANCELADO').count(),
        'kpi_confirmadas_hoje': hoje_qs.filter(status='CONFIRMADO').count(),
        'kpi_em_atendimento': hoje_qs.filter(status='EM_ATENDIMENTO').count(),
        'kpi_concluidos': Agendamento.objects.filter(status='CONCLUIDO').count(),
        'status_choices': Agendamento.STATUS_CHOICES,
    }
    return render(request, 'agendamentos/lista.html', context)


@login_required
def agendamento_novo(request):
    initial = {}
    paciente_id = request.GET.get('paciente')
    if paciente_id and paciente_id.isdigit():
        initial['paciente'] = int(paciente_id)
    if not request.POST:
        agora_local = timezone.localtime() + timedelta(hours=1)
        initial['data_hora'] = agora_local.replace(minute=0, second=0, microsecond=0).strftime(
            '%Y-%m-%dT%H:%M'
        )
        initial['duracao_minutos'] = 30
        initial['valor'] = Decimal('150.00')

    form = AgendamentoForm(request.POST or None, initial=initial)
    if request.method == 'POST' and form.is_valid():
        agendamento = form.save(commit=False)
        agendamento.criado_por = request.user
        agendamento.save()

        # Gera lançamento financeiro automaticamente
        if agendamento.valor and agendamento.valor > 0:
            motivo_low = (agendamento.especialidade_motivo or '').lower()
            perfil_prof = getattr(agendamento.profissional, 'perfil', None)
            if 'fisio' in motivo_low or (perfil_prof and perfil_prof.cargo == 'FISIOTERAPEUTA'):
                categoria_auto = 'FISIOTERAPIA'
            elif 'exame' in motivo_low or 'procedimento' in motivo_low:
                categoria_auto = 'EXAME_PROCEDIMENTO'
            else:
                categoria_auto = 'CONSULTA'

            LancamentoFinanceiro.objects.create(
                agendamento=agendamento,
                paciente=agendamento.paciente,
                descricao=f'Consulta ({agendamento.especialidade_motivo}) - {agendamento.paciente.nome_completo}',
                tipo='RECEITA',
                categoria=categoria_auto,
                valor=agendamento.valor,
                forma_pagamento='PIX',
                status='PENDENTE',
                data_vencimento=timezone.localdate(agendamento.data_hora),
                registrado_por=request.user,
            )

        registrar_auditoria(
            request,
            'CRIOU_AGENDAMENTO',
            f'Agendamento #{agendamento.pk} criado para {agendamento.paciente.nome_completo}.',
        )
        messages.success(request, 'Consulta agendada com sucesso!')
        return redirect('agendamentos_lista')

    return render(
        request,
        'agendamentos/form.html',
        {'nav_ativo': 'agendamentos', 'form': form, 'titulo': 'Cadastrar Novo Agendamento'},
    )


@login_required
def agendamento_editar(request, pk):
    agendamento = get_object_or_404(Agendamento, pk=pk)
    form = AgendamentoForm(request.POST or None, instance=agendamento)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Agendamento atualizado com sucesso.')
        return redirect('agendamentos_lista')
    return render(
        request,
        'agendamentos/form.html',
        {
            'nav_ativo': 'agendamentos',
            'form': form,
            'agendamento': agendamento,
            'titulo': f'Editar Agendamento #{agendamento.pk}',
        },
    )


@login_required
@require_POST
def agendamento_status(request, pk):
    agendamento = get_object_or_404(Agendamento, pk=pk)
    novo_status = request.POST.get('status')
    validos = dict(Agendamento.STATUS_CHOICES)
    if novo_status in validos:
        agendamento.status = novo_status
        agendamento.save()
        messages.success(
            request,
            f'Status da consulta de {agendamento.paciente.nome_completo} atualizado para "{validos[novo_status]}".',
        )
    next_url = request.POST.get('next') or 'agendamentos_lista'
    return redirect(next_url)


# ---------------------------------------------------------------------------
# Central de Lembretes Automáticos (Figura 4)
# ---------------------------------------------------------------------------

@login_required
def lembretes_lista(request):
    status = request.GET.get('status') or ''
    canal = request.GET.get('canal') or ''

    lembretes = Lembrete.objects.select_related(
        'agendamento', 'agendamento__paciente', 'agendamento__profissional'
    )
    if status:
        lembretes = lembretes.filter(status=status)
    if canal:
        lembretes = lembretes.filter(canal=canal)

    context = {
        'nav_ativo': 'lembretes',
        'lembretes': lembretes,
        'status': status,
        'canal': canal,
        'total_pendentes': Lembrete.objects.filter(status='PENDENTE').count(),
        'total_enviados': Lembrete.objects.filter(status='ENVIADO').count(),
        'status_choices': Lembrete.STATUS_CHOICES,
        'canal_choices': Lembrete.CANAL_CHOICES,
    }
    return render(request, 'lembretes/lista.html', context)


@login_required
@require_POST
def lembretes_gerar(request):
    agora = timezone.now()
    limite = agora + timedelta(days=7)
    proximas = Agendamento.objects.filter(
        data_hora__gte=agora, data_hora__lte=limite
    ).exclude(status__in=['CANCELADO', 'CONCLUIDO'])

    criados = 0
    for ag in proximas:
        if not ag.lembretes.exists():
            data_fmt = timezone.localtime(ag.data_hora).strftime('%d/%m/%Y às %H:%M')
            prof = ag.profissional.get_full_name() or ag.profissional.username
            sala_txt = f' na sala {ag.sala.nome}' if ag.sala else ''
            texto = (
                f'Lembrete MedFlow: Sua consulta presencial com {prof}{sala_txt} está agendada para '
                f'{data_fmt}. Chegue com 15 minutos de antecedência.'
            )
            Lembrete.objects.create(
                agendamento=ag,
                canal='SMS',
                programado_para=ag.data_hora - timedelta(hours=2),
                status='PENDENTE',
                mensagem=texto,
            )
            criados += 1

    if criados:
        messages.success(request, f'{criados} lembrete(s) gerado(s) para os próximos 7 dias.')
    else:
        messages.info(request, 'Todas as consultas dos próximos 7 dias já possuem lembretes.')
    return redirect('lembretes_lista')


@login_required
@require_POST
def lembrete_disparar(request, pk):
    lembrete = get_object_or_404(Lembrete, pk=pk)
    lembrete.status = 'ENVIADO'
    lembrete.enviado_em = timezone.now()
    lembrete.save()
    registrar_auditoria(
        request,
        'DISPAROU_LEMBRETE',
        f'Lembrete #{lembrete.pk} ({lembrete.get_canal_display()}) enviado para {lembrete.agendamento.paciente.nome_completo}.',
    )
    messages.success(
        request,
        f'Lembrete via {lembrete.get_canal_display()} enviado para {lembrete.agendamento.paciente.nome_completo}.',
    )
    return redirect('lembretes_lista')


# ---------------------------------------------------------------------------
# Catálogo Clínico: Tags, Doenças e Medicamentos
# ---------------------------------------------------------------------------

@login_required
def catalogo_view(request):
    aba = request.GET.get('aba') or 'tags'
    context = {
        'nav_ativo': 'catalogo',
        'aba': aba,
        'tags': Tag.objects.annotate(total_pacientes=Count('pacientes')),
        'doencas': Doenca.objects.annotate(total_pacientes=Count('pacientes')),
        'medicamentos': Medicamento.objects.annotate(total_pacientes=Count('pacientes')),
        'form_tag': TagForm(),
        'form_doenca': DoencaForm(),
        'form_medicamento': MedicamentoForm(),
    }
    return render(request, 'catalogo/index.html', context)


@login_required
def tag_criar_editar(request, pk=None):
    instancia = get_object_or_404(Tag, pk=pk) if pk else None
    form = TagForm(request.POST or None, instance=instancia)
    if request.method == 'POST' and form.is_valid():
        tag = form.save()
        messages.success(request, f'Tag "{tag.nome}" salva com sucesso.')
        return redirect('/catalogo/?aba=tags')
    return render(
        request,
        'catalogo/form_item.html',
        {
            'nav_ativo': 'catalogo',
            'form': form,
            'titulo': 'Editar Tag' if instancia else 'Adicionar Nova Tag',
            'voltar_url': '/catalogo/?aba=tags',
        },
    )


@login_required
@require_POST
def tag_excluir(request, pk):
    tag = get_object_or_404(Tag, pk=pk)
    nome = tag.nome
    tag.delete()
    messages.info(request, f'Tag "{nome}" removida.')
    return redirect('/catalogo/?aba=tags')


@login_required
def doenca_criar_editar(request, pk=None):
    instancia = get_object_or_404(Doenca, pk=pk) if pk else None
    form = DoencaForm(request.POST or None, instance=instancia)
    if request.method == 'POST' and form.is_valid():
        doenca = form.save()
        messages.success(request, f'Doença/Comorbidade "{doenca.nome}" salva com sucesso.')
        return redirect('/catalogo/?aba=doencas')
    return render(
        request,
        'catalogo/form_item.html',
        {
            'nav_ativo': 'catalogo',
            'form': form,
            'titulo': 'Editar Doença / Comorbidade' if instancia else 'Adicionar Doença / Comorbidade',
            'voltar_url': '/catalogo/?aba=doencas',
        },
    )


@login_required
@require_POST
def doenca_excluir(request, pk):
    doenca = get_object_or_404(Doenca, pk=pk)
    nome = doenca.nome
    doenca.delete()
    messages.info(request, f'Doença "{nome}" removida.')
    return redirect('/catalogo/?aba=doencas')


@login_required
def medicamento_criar_editar(request, pk=None):
    instancia = get_object_or_404(Medicamento, pk=pk) if pk else None
    form = MedicamentoForm(request.POST or None, instance=instancia)
    if request.method == 'POST' and form.is_valid():
        med = form.save()
        messages.success(request, f'Medicamento "{med.nome}" salvo com sucesso.')
        return redirect('/catalogo/?aba=medicamentos')
    return render(
        request,
        'catalogo/form_item.html',
        {
            'nav_ativo': 'catalogo',
            'form': form,
            'titulo': 'Editar Medicamento' if instancia else 'Adicionar Medicamento',
            'voltar_url': '/catalogo/?aba=medicamentos',
        },
    )


@login_required
@require_POST
def medicamento_excluir(request, pk):
    med = get_object_or_404(Medicamento, pk=pk)
    nome = med.nome
    med.delete()
    messages.info(request, f'Medicamento "{nome}" removido.')
    return redirect('/catalogo/?aba=medicamentos')


# ---------------------------------------------------------------------------
# Recursos: Salas e Equipamentos (Alocação On-Premise)
# ---------------------------------------------------------------------------

@login_required
def recursos_view(request):
    return render(
        request,
        'recursos/index.html',
        {
            'nav_ativo': 'recursos',
            'salas': Sala.objects.all(),
            'equipamentos': Equipamento.objects.select_related('sala_padrao').all(),
            'form_sala': SalaForm(),
            'form_equipamento': EquipamentoForm(),
        },
    )


@login_required
def sala_criar_editar(request, pk=None):
    instancia = get_object_or_404(Sala, pk=pk) if pk else None
    form = SalaForm(request.POST or None, instance=instancia)
    if request.method == 'POST' and form.is_valid():
        sala = form.save()
        messages.success(request, f'Sala "{sala.nome}" salva com sucesso.')
        return redirect('recursos_view')
    return render(
        request,
        'catalogo/form_item.html',
        {
            'nav_ativo': 'recursos',
            'form': form,
            'titulo': 'Editar Sala' if instancia else 'Cadastrar Nova Sala',
            'voltar_url': '/recursos/',
        },
    )


@login_required
def equipamento_criar_editar(request, pk=None):
    instancia = get_object_or_404(Equipamento, pk=pk) if pk else None
    form = EquipamentoForm(request.POST or None, instance=instancia)
    if request.method == 'POST' and form.is_valid():
        eq = form.save()
        messages.success(request, f'Equipamento "{eq.nome}" salvo com sucesso.')
        return redirect('recursos_view')
    return render(
        request,
        'catalogo/form_item.html',
        {
            'nav_ativo': 'recursos',
            'form': form,
            'titulo': 'Editar Equipamento' if instancia else 'Cadastrar Novo Equipamento',
            'voltar_url': '/recursos/',
        },
    )


# ---------------------------------------------------------------------------
# Financeiro (Faturamento, Fluxo de Caixa e Estatísticas Gerenciais)
# ---------------------------------------------------------------------------

@login_required
def financeiro_lista(request):
    periodo = (request.GET.get('periodo') or 'todos').strip()
    data_inicio_str = (request.GET.get('data_inicio') or '').strip()
    data_fim_str = (request.GET.get('data_fim') or '').strip()

    stats = calcular_estatisticas_financeiras(
        periodo=periodo,
        data_inicio_str=data_inicio_str,
        data_fim_str=data_fim_str,
    )
    lancamentos, filtros = filtrar_lancamentos_financeiros(
        stats['base_qs'], request.GET, stats['hoje']
    )

    p_info = stats['periodo_info']
    data_inicio_val = p_info['data_inicio'].isoformat() if (p_info['periodo'] == 'personalizado' and p_info['data_inicio']) else ''
    data_fim_val = p_info['data_fim'].isoformat() if (p_info['periodo'] == 'personalizado' and p_info['data_fim']) else ''

    context = {
        'nav_ativo': 'financeiro',
        'lancamentos': lancamentos,
        'periodo': p_info['periodo'],
        'periodo_label': p_info['periodo_label'],
        'data_inicio': data_inicio_val,
        'data_fim': data_fim_val,
        'query_string': request.GET.urlencode(),
        'status_choices': LancamentoFinanceiro.STATUS_CHOICES,
        'tipo_choices': LancamentoFinanceiro.TIPO_CHOICES,
        'forma_choices': LancamentoFinanceiro.FORMA_CHOICES,
        'categoria_receita_choices': LancamentoFinanceiro.CATEGORIA_RECEITA_CHOICES,
        'categoria_despesa_choices': LancamentoFinanceiro.CATEGORIA_DESPESA_CHOICES,
        **stats,
        **filtros,
    }
    return render(request, 'financeiro/lista.html', context)


@login_required
def financeiro_novo(request):
    form = LancamentoFinanceiroForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        lanc = form.save(commit=False)
        lanc.registrado_por = request.user
        if lanc.status == 'PAGO' and not lanc.data_pagamento:
            lanc.data_pagamento = timezone.localdate()
        elif lanc.status != 'PAGO':
            lanc.data_pagamento = None
        lanc.save()
        registrar_auditoria(
            request,
            'CRIOU_LANCAMENTO_FINANCEIRO',
            f'Lançamento "{lanc.descricao}" ({lanc.get_tipo_display()} · R$ {lanc.valor}) registrado.',
        )
        messages.success(request, 'Lançamento financeiro registrado.')
        return redirect('financeiro_lista')
    return render(
        request,
        'catalogo/form_item.html',
        {
            'nav_ativo': 'financeiro',
            'form': form,
            'titulo': 'Novo Lançamento Financeiro',
            'voltar_url': '/financeiro/',
        },
    )


@login_required
def financeiro_editar(request, pk):
    lanc = get_object_or_404(LancamentoFinanceiro, pk=pk)
    form = LancamentoFinanceiroForm(request.POST or None, instance=lanc)
    if request.method == 'POST' and form.is_valid():
        obj = form.save(commit=False)
        if obj.status == 'PAGO' and not obj.data_pagamento:
            obj.data_pagamento = timezone.localdate()
        elif obj.status != 'PAGO':
            obj.data_pagamento = None
        obj.save()
        registrar_auditoria(
            request,
            'EDITOU_LANCAMENTO_FINANCEIRO',
            f'Lançamento #{obj.pk} ("{obj.descricao}") atualizado para R$ {obj.valor} ({obj.get_status_display()}).',
        )
        messages.success(request, 'Lançamento financeiro atualizado com sucesso.')
        return redirect('financeiro_lista')
    return render(
        request,
        'catalogo/form_item.html',
        {
            'nav_ativo': 'financeiro',
            'form': form,
            'titulo': f'Editar Lançamento — {lanc.descricao}',
            'voltar_url': '/financeiro/',
        },
    )


@login_required
@require_POST
def financeiro_status(request, pk):
    lanc = get_object_or_404(LancamentoFinanceiro, pk=pk)
    novo_status = request.POST.get('status')
    if novo_status in ('PAGO', 'PENDENTE', 'CANCELADO'):
        lanc.status = novo_status
        lanc.data_pagamento = timezone.localdate() if novo_status == 'PAGO' else None
        lanc.save()
        registrar_auditoria(
            request,
            'ATUALIZOU_STATUS_FINANCEIRO',
            f'Lançamento #{lanc.pk} ("{lanc.descricao}") marcado como {lanc.get_status_display()}.',
        )
        messages.success(
            request, f'Lançamento "{lanc.descricao}" marcado como {lanc.get_status_display()}.'
        )
    next_url = (request.POST.get('next') or '').strip()
    if next_url.startswith('/financeiro/'):
        return redirect(next_url)
    return redirect('financeiro_lista')


@login_required
def financeiro_exportar_csv(request):
    periodo = (request.GET.get('periodo') or 'todos').strip()
    data_inicio_str = (request.GET.get('data_inicio') or '').strip()
    data_fim_str = (request.GET.get('data_fim') or '').strip()

    stats = calcular_estatisticas_financeiras(
        periodo=periodo,
        data_inicio_str=data_inicio_str,
        data_fim_str=data_fim_str,
    )
    lancamentos, _ = filtrar_lancamentos_financeiros(
        stats['base_qs'], request.GET, stats['hoje']
    )

    hoje_str = stats['hoje'].strftime('%Y-%m-%d')
    response = HttpResponse(content_type='text/csv; charset=utf-8-sig')
    response['Content-Disposition'] = f'attachment; filename="medflow-financeiro-{hoje_str}.csv"'
    response.write('\ufeff')

    writer = csv.writer(response, delimiter=';')
    writer.writerow(
        [
            'Data Vencimento',
            'Data Pagamento',
            'Descrição',
            'Tipo',
            'Categoria',
            'Forma de Pagamento',
            'Status',
            'Situação',
            'Paciente',
            'Convênio',
            'Profissional',
            'Valor (R$)',
            'Observações',
        ]
    )

    for l in lancamentos:
        situacao = (
            f'Atrasado ({l.dias_atraso}d)'
            if l.esta_atrasado
            else l.get_status_display()
        )
        prof_nome = ''
        if l.agendamento_id and l.agendamento.profissional_id:
            prof = l.agendamento.profissional
            prof_nome = prof.get_full_name() or prof.username
        valor_sinal = l.valor if l.tipo == 'RECEITA' else -l.valor
        writer.writerow(
            [
                l.data_vencimento.strftime('%d/%m/%Y'),
                l.data_pagamento.strftime('%d/%m/%Y') if l.data_pagamento else '',
                l.descricao,
                l.get_tipo_display(),
                l.get_categoria_display(),
                l.get_forma_pagamento_display(),
                l.get_status_display(),
                situacao,
                l.paciente.nome_completo if l.paciente_id else '',
                l.paciente.convenio if l.paciente_id else '',
                prof_nome,
                f'{valor_sinal:.2f}'.replace('.', ','),
                l.observacoes,
            ]
        )

    registrar_auditoria(
        request,
        'EXPORTOU_FINANCEIRO_CSV',
        f'Exportação CSV do módulo financeiro ({stats["periodo_info"]["periodo_label"]}).',
    )
    return response


# ---------------------------------------------------------------------------
# Gestão de Usuários e Auditoria LGPD (Somente Administradores)
# ---------------------------------------------------------------------------

@admin_required
def usuarios_lista(request):
    usuarios = User.objects.select_related('perfil').order_by('first_name', 'username')
    for u in usuarios:
        obter_perfil(u)
    logs = LogAuditoria.objects.select_related('usuario').all()[:30]
    return render(
        request,
        'usuarios/lista.html',
        {'nav_ativo': 'usuarios', 'usuarios': usuarios, 'logs': logs},
    )


@admin_required
def usuario_novo(request):
    form = UsuarioCreateForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        novo_user = form.save()
        registrar_auditoria(
            request,
            'CRIOU_USUARIO',
            f'Novo usuário "{novo_user.username}" criado com cargo {novo_user.perfil.get_cargo_display()}.',
        )
        messages.success(request, f'Usuário "{novo_user.username}" cadastrado com sucesso.')
        return redirect('usuarios_lista')
    return render(
        request,
        'catalogo/form_item.html',
        {
            'nav_ativo': 'usuarios',
            'form': form,
            'titulo': 'Cadastrar Novo Usuário da Clínica',
            'voltar_url': '/usuarios/',
        },
    )


@admin_required
def usuario_editar(request, pk):
    alvo = get_object_or_404(User, pk=pk)
    perfil = obter_perfil(alvo)
    if request.method == 'POST':
        form = UsuarioEditForm(request.POST)
        if form.is_valid():
            alvo.first_name = form.cleaned_data['first_name']
            alvo.last_name = form.cleaned_data['last_name']
            alvo.email = form.cleaned_data['email']
            alvo.is_active = form.cleaned_data['is_active']
            alvo.is_staff = form.cleaned_data['cargo'] == 'ADMIN'
            if form.cleaned_data.get('nova_senha'):
                alvo.set_password(form.cleaned_data['nova_senha'])
            alvo.save()

            perfil.cargo = form.cleaned_data['cargo']
            perfil.especialidade = form.cleaned_data['especialidade']
            perfil.registro_conselho = form.cleaned_data['registro_conselho']
            perfil.telefone = form.cleaned_data['telefone']
            perfil.save()

            registrar_auditoria(
                request,
                'EDITOU_USUARIO',
                f'Permissões/dados do usuário "{alvo.username}" atualizados.',
            )
            messages.success(request, f'Usuário "{alvo.username}" atualizado com sucesso.')
            return redirect('usuarios_lista')
    else:
        form = UsuarioEditForm(
            initial={
                'first_name': alvo.first_name,
                'last_name': alvo.last_name,
                'email': alvo.email,
                'cargo': perfil.cargo,
                'especialidade': perfil.especialidade,
                'registro_conselho': perfil.registro_conselho,
                'telefone': perfil.telefone,
                'is_active': alvo.is_active,
            }
        )
    return render(
        request,
        'catalogo/form_item.html',
        {
            'nav_ativo': 'usuarios',
            'form': form,
            'titulo': f'Editar Usuário — {alvo.username}',
            'voltar_url': '/usuarios/',
        },
    )


# ---------------------------------------------------------------------------
# API AJAX — Busca e criação rápida de Tags, Doenças e Medicamentos
# ---------------------------------------------------------------------------

def _serializar_item_catalogo(tipo, obj):
    if tipo == 'tags':
        return {
            'id': obj.pk,
            'label': obj.nome,
            'sub': obj.descricao or 'Tag clínica',
            'cor': obj.cor,
        }
    if tipo == 'doencas':
        cid = f'CID-10: {obj.cid_10}' if obj.cid_10 else 'Sem CID'
        return {
            'id': obj.pk,
            'label': str(obj),
            'sub': f'{cid} · {obj.get_gravidade_display()}',
            'cor': 'amber',
        }
    return {
        'id': obj.pk,
        'label': str(obj),
        'sub': f'{obj.get_forma_farmaceutica_display()}'
        + (f' · {obj.principio_ativo}' if obj.principio_ativo else ''),
        'cor': 'blue',
    }


@login_required
def api_catalogo_buscar(request, tipo):
    if tipo not in ('tags', 'doencas', 'medicamentos'):
        return JsonResponse({'error': 'Tipo de catálogo inválido.'}, status=400)

    q = (request.GET.get('q') or '').strip()

    if tipo == 'tags':
        qs = Tag.objects.all()
        if q:
            qs = qs.filter(Q(nome__icontains=q) | Q(descricao__icontains=q))
    elif tipo == 'doencas':
        qs = Doenca.objects.all()
        if q:
            qs = qs.filter(
                Q(nome__icontains=q) | Q(cid_10__icontains=q) | Q(descricao__icontains=q)
            )
    else:
        qs = Medicamento.objects.all()
        if q:
            qs = qs.filter(
                Q(nome__icontains=q)
                | Q(principio_ativo__icontains=q)
                | Q(dosagem__icontains=q)
            )

    itens = [_serializar_item_catalogo(tipo, obj) for obj in qs[:25]]
    return JsonResponse({'results': itens, 'query': q})


@login_required
@require_POST
def api_catalogo_criar(request, tipo):
    if tipo not in ('tags', 'doencas', 'medicamentos'):
        return JsonResponse({'error': 'Tipo de catálogo inválido.'}, status=400)

    nome = (request.POST.get('nome') or '').strip()
    if not nome:
        return JsonResponse({'error': 'Informe um nome válido.'}, status=400)

    if tipo == 'tags':
        cor = request.POST.get('cor') or 'amber'
        obj, criado = Tag.objects.get_or_create(
            nome__iexact=nome,
            defaults={'nome': nome, 'cor': cor},
        )
    elif tipo == 'doencas':
        obj, criado = Doenca.objects.get_or_create(
            nome__iexact=nome,
            defaults={'nome': nome, 'gravidade': 'CRONICA'},
        )
    else:
        dosagem = (request.POST.get('dosagem') or 'Conforme prescrição').strip()
        obj, criado = Medicamento.objects.get_or_create(
            nome__iexact=nome,
            defaults={'nome': nome, 'dosagem': dosagem, 'forma_farmaceutica': 'COMPRIMIDO'},
        )

    registrar_auditoria(
        request,
        f'AJAX_CRIOU_{tipo.upper()}',
        f'Item "{obj}" {"criado" if criado else "reutilizado"} via busca AJAX.',
    )
    return JsonResponse(
        {'item': _serializar_item_catalogo(tipo, obj), 'criado': criado},
        status=201 if criado else 200,
    )


# ---------------------------------------------------------------------------
# Anexos (PDFs e Imagens) — Perfis de Pacientes e de Usuários
# ---------------------------------------------------------------------------

def _servir_anexo(request, anexo):
    if not anexo.arquivo:
        raise Http404('Arquivo não encontrado.')
    try:
        fh = anexo.arquivo.open('rb')
    except FileNotFoundError:
        raise Http404('Arquivo não encontrado no servidor local.')

    download = request.GET.get('download') == '1'
    return FileResponse(
        fh,
        as_attachment=download,
        filename=anexo.nome_arquivo,
        content_type=anexo.content_type,
    )


@login_required
@require_POST
def paciente_anexo_criar(request, pk):
    paciente = get_object_or_404(Paciente, pk=pk)
    form = AnexoPacienteForm(request.POST, request.FILES)
    if form.is_valid():
        anexo = form.save(commit=False)
        anexo.paciente = paciente
        anexo.enviado_por = request.user
        anexo.save()
        registrar_auditoria(
            request,
            'ADICIONOU_ANEXO_PACIENTE',
            f'Arquivo "{anexo.titulo}" ({anexo.nome_arquivo}) atribuído ao paciente {paciente.nome_completo}.',
        )
        messages.success(request, f'Arquivo "{anexo.titulo}" anexado ao perfil do paciente.')
    else:
        erros = '; '.join(
            str(err) for field_errs in form.errors.values() for err in field_errs
        )
        messages.error(request, f'Não foi possível enviar o arquivo: {erros}')
    return redirect('paciente_detalhe', pk=paciente.pk)


@login_required
def paciente_anexo_arquivo(request, anexo_id):
    anexo = get_object_or_404(AnexoPaciente.objects.select_related('paciente'), pk=anexo_id)
    return _servir_anexo(request, anexo)


@login_required
@require_POST
def paciente_anexo_excluir(request, anexo_id):
    anexo = get_object_or_404(AnexoPaciente.objects.select_related('paciente'), pk=anexo_id)
    paciente_pk = anexo.paciente_id
    titulo = anexo.titulo
    if anexo.arquivo:
        anexo.arquivo.delete(save=False)
    anexo.delete()
    registrar_auditoria(
        request,
        'EXCLUIU_ANEXO_PACIENTE',
        f'Arquivo "{titulo}" removido do perfil do paciente #{paciente_pk}.',
    )
    messages.info(request, f'Arquivo "{titulo}" removido do perfil do paciente.')
    return redirect('paciente_detalhe', pk=paciente_pk)


def _pode_gerenciar_perfil_usuario(request_user, alvo_user):
    perfil_req = obter_perfil(request_user)
    return bool(perfil_req and (perfil_req.is_admin or request_user.pk == alvo_user.pk))


@login_required
def usuario_perfil(request, pk):
    alvo = get_object_or_404(User, pk=pk)
    if not _pode_gerenciar_perfil_usuario(request.user, alvo):
        messages.error(
            request,
            'Acesso negado: você só pode visualizar ou gerenciar anexos do seu próprio perfil.',
        )
        return redirect('painel')

    perfil_alvo = obter_perfil(alvo)
    anexos = perfil_alvo.anexos.select_related('enviado_por').all()
    foto_perfil = next((a for a in anexos if a.categoria == 'FOTO_PERFIL' and a.is_imagem), None)

    return render(
        request,
        'usuarios/perfil.html',
        {
            'nav_ativo': 'usuarios' if obter_perfil(request.user).is_admin else 'painel',
            'usuario_alvo': alvo,
            'perfil_alvo': perfil_alvo,
            'anexos': anexos,
            'foto_perfil': foto_perfil,
            'form_anexo': AnexoUsuarioForm(),
        },
    )


@login_required
@require_POST
def usuario_anexo_criar(request, pk):
    alvo = get_object_or_404(User, pk=pk)
    if not _pode_gerenciar_perfil_usuario(request.user, alvo):
        messages.error(request, 'Acesso negado para enviar arquivos a este perfil.')
        return redirect('painel')

    perfil_alvo = obter_perfil(alvo)
    form = AnexoUsuarioForm(request.POST, request.FILES)
    if form.is_valid():
        anexo = form.save(commit=False)
        anexo.perfil = perfil_alvo
        anexo.enviado_por = request.user
        anexo.save()
        registrar_auditoria(
            request,
            'ADICIONOU_ANEXO_USUARIO',
            f'Arquivo "{anexo.titulo}" ({anexo.nome_arquivo}) atribuído ao perfil de {alvo.username}.',
        )
        messages.success(request, f'Arquivo "{anexo.titulo}" adicionado ao perfil de {alvo.get_full_name() or alvo.username}.')
    else:
        erros = '; '.join(
            str(err) for field_errs in form.errors.values() for err in field_errs
        )
        messages.error(request, f'Não foi possível enviar o arquivo: {erros}')
    return redirect('usuario_perfil', pk=alvo.pk)


@login_required
def usuario_anexo_arquivo(request, anexo_id):
    anexo = get_object_or_404(
        AnexoUsuario.objects.select_related('perfil', 'perfil__user'), pk=anexo_id
    )
    if not _pode_gerenciar_perfil_usuario(request.user, anexo.perfil.user):
        messages.error(request, 'Acesso negado a este arquivo.')
        return redirect('painel')
    return _servir_anexo(request, anexo)


@login_required
@require_POST
def usuario_anexo_excluir(request, anexo_id):
    anexo = get_object_or_404(
        AnexoUsuario.objects.select_related('perfil', 'perfil__user'), pk=anexo_id
    )
    alvo = anexo.perfil.user
    if not _pode_gerenciar_perfil_usuario(request.user, alvo):
        messages.error(request, 'Acesso negado para excluir este arquivo.')
        return redirect('painel')

    titulo = anexo.titulo
    if anexo.arquivo:
        anexo.arquivo.delete(save=False)
    anexo.delete()
    registrar_auditoria(
        request,
        'EXCLUIU_ANEXO_USUARIO',
        f'Arquivo "{titulo}" removido do perfil de {alvo.username}.',
    )
    messages.info(request, f'Arquivo "{titulo}" removido do perfil.')
    return redirect('usuario_perfil', pk=alvo.pk)


