from datetime import date, timedelta
import mimetypes
import os

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from .validators import (
    formatar_cpf,
    mascarar_cpf,
    validar_arquivo_pdf_ou_imagem,
    validar_cpf,
)


class PerfilUsuario(models.Model):
    CARGO_CHOICES = [
        ('ADMIN', 'Administrador / Gestor'),
        ('MEDICO', 'Médico(a)'),
        ('FISIOTERAPEUTA', 'Fisioterapeuta'),
        ('RECEPCIONISTA', 'Recepcionista'),
    ]

    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name='perfil', verbose_name='Usuário'
    )
    cargo = models.CharField(
        max_length=20, choices=CARGO_CHOICES, default='RECEPCIONISTA', verbose_name='Cargo'
    )
    especialidade = models.CharField(
        max_length=120, blank=True, verbose_name='Especialidade'
    )
    registro_conselho = models.CharField(
        max_length=50, blank=True, verbose_name='Registro Profissional (CRM/CREFITO)'
    )
    telefone = models.CharField(max_length=25, blank=True, verbose_name='Telefone')
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Perfil de Usuário'
        verbose_name_plural = 'Perfis de Usuários'
        ordering = ['user__first_name', 'user__username']

    def __str__(self):
        nome = self.user.get_full_name() or self.user.username
        if self.especialidade:
            return f'{nome} - {self.especialidade}'
        return f'{nome} ({self.get_cargo_display()})'

    @property
    def is_admin(self):
        return self.cargo == 'ADMIN' or self.user.is_superuser

    @property
    def is_profissional(self):
        return self.cargo in ('MEDICO', 'FISIOTERAPEUTA')

    @property
    def is_recepcionista(self):
        return self.cargo == 'RECEPCIONISTA'

    @property
    def pode_acessar_prontuario(self):
        return self.is_admin or self.is_profissional

    @property
    def pode_gerenciar_usuarios(self):
        return self.is_admin


class Tag(models.Model):
    COR_CHOICES = [
        ('amber', 'Âmbar (Alerta Clínico)'),
        ('red', 'Vermelho (Alta Prioridade)'),
        ('teal', 'Verde-Água (Acompanhamento)'),
        ('blue', 'Azul (Informativo)'),
        ('purple', 'Roxo (Especial)'),
        ('green', 'Verde (Estável)'),
        ('slate', 'Cinza (Geral)'),
    ]

    nome = models.CharField(max_length=60, unique=True, verbose_name='Nome da Tag')
    cor = models.CharField(
        max_length=15, choices=COR_CHOICES, default='amber', verbose_name='Cor do Marcador'
    )
    descricao = models.TextField(blank=True, verbose_name='Descrição')
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Tag'
        verbose_name_plural = 'Tags'
        ordering = ['nome']

    def __str__(self):
        return self.nome


class Doenca(models.Model):
    GRAVIDADE_CHOICES = [
        ('LEVE', 'Leve'),
        ('MODERADA', 'Moderada'),
        ('CRONICA', 'Crônica'),
        ('GRAVE', 'Grave'),
    ]

    nome = models.CharField(max_length=120, unique=True, verbose_name='Nome da Doença / Comorbidade')
    cid_10 = models.CharField(max_length=20, blank=True, verbose_name='Código CID-10')
    gravidade = models.CharField(
        max_length=15, choices=GRAVIDADE_CHOICES, default='CRONICA', verbose_name='Classificação'
    )
    descricao = models.TextField(blank=True, verbose_name='Descrição Clínica')
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Doença / Comorbidade'
        verbose_name_plural = 'Doenças / Comorbidades'
        ordering = ['nome']

    def __str__(self):
        if self.cid_10:
            return f'{self.nome} ({self.cid_10})'
        return self.nome


class Medicamento(models.Model):
    FORMA_CHOICES = [
        ('COMPRIMIDO', 'Comprimido'),
        ('CAPSULA', 'Cápsula'),
        ('SOLUCAO', 'Solução Oral / Gotas'),
        ('INJETAVEL', 'Injetável'),
        ('POMADA', 'Pomada / Creme'),
        ('SPRAY', 'Spray / Inalatório'),
        ('OUTRO', 'Outro'),
    ]

    nome = models.CharField(max_length=120, unique=True, verbose_name='Nome do Medicamento')
    principio_ativo = models.CharField(
        max_length=120, blank=True, verbose_name='Princípio Ativo'
    )
    dosagem = models.CharField(max_length=60, verbose_name='Dosagem (ex: 50mg)')
    forma_farmaceutica = models.CharField(
        max_length=20, choices=FORMA_CHOICES, default='COMPRIMIDO', verbose_name='Forma Farmacêutica'
    )
    contraindicacoes = models.TextField(blank=True, verbose_name='Contraindicações / Alertas')
    descricao = models.TextField(blank=True, verbose_name='Indicação / Descrição')
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Medicamento'
        verbose_name_plural = 'Medicamentos'
        ordering = ['nome']

    def __str__(self):
        return f'{self.nome} {self.dosagem}'


class Paciente(models.Model):
    TIPO_SANGUINEO_CHOICES = [
        ('NI', 'Não informado'),
        ('A+', 'A+'),
        ('A-', 'A-'),
        ('B+', 'B+'),
        ('B-', 'B-'),
        ('AB+', 'AB+'),
        ('AB-', 'AB-'),
        ('O+', 'O+'),
        ('O-', 'O-'),
    ]

    nome_completo = models.CharField(max_length=150, verbose_name='Nome Completo')
    cpf = models.CharField(
        max_length=14, unique=True, validators=[validar_cpf], verbose_name='CPF'
    )
    data_nascimento = models.DateField(verbose_name='Data de Nascimento')
    telefone = models.CharField(max_length=25, verbose_name='Telefone / WhatsApp')
    email = models.EmailField(blank=True, verbose_name='E-mail')
    endereco = models.CharField(max_length=255, blank=True, verbose_name='Endereço')
    convenio = models.CharField(
        max_length=80, blank=True, default='Particular', verbose_name='Convênio / Plano'
    )
    tipo_sanguineo = models.CharField(
        max_length=3, choices=TIPO_SANGUINEO_CHOICES, default='NI', verbose_name='Tipo Sanguíneo'
    )
    alergias = models.TextField(blank=True, verbose_name='Alergias Conhecidas')
    descricao = models.TextField(
        blank=True,
        verbose_name='Descrição Clínica e Observações do Paciente',
        help_text='Resumo clínico, histórico relevante e observações gerais editáveis.',
    )
    tags = models.ManyToManyField(
        Tag, blank=True, related_name='pacientes', verbose_name='Tags (ex: Hipertenso)'
    )
    doencas = models.ManyToManyField(
        Doenca, blank=True, related_name='pacientes', verbose_name='Doenças / Comorbidades'
    )
    medicamentos_continuos = models.ManyToManyField(
        Medicamento,
        blank=True,
        related_name='pacientes',
        verbose_name='Medicamentos de Uso Contínuo',
    )
    ativo = models.BooleanField(default=True, verbose_name='Cadastro Ativo')
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Paciente'
        verbose_name_plural = 'Pacientes'
        ordering = ['nome_completo']

    def save(self, *args, **kwargs):
        self.cpf = formatar_cpf(self.cpf)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.nome_completo

    @property
    def idade(self):
        if not self.data_nascimento:
            return 0
        hoje = date.today()
        return (
            hoje.year
            - self.data_nascimento.year
            - ((hoje.month, hoje.day) < (self.data_nascimento.month, self.data_nascimento.day))
        )

    @property
    def cpf_mascarado(self):
        return mascarar_cpf(self.cpf)


class Sala(models.Model):
    TIPO_CHOICES = [
        ('CONSULTORIO', 'Consultório Médico'),
        ('FISIOTERAPIA', 'Sala de Fisioterapia / Bem-Estar'),
        ('EXAME', 'Sala de Exames'),
        ('PROCEDIMENTO', 'Sala de Procedimentos'),
    ]

    nome = models.CharField(max_length=80, unique=True, verbose_name='Nome da Sala')
    tipo = models.CharField(
        max_length=20, choices=TIPO_CHOICES, default='CONSULTORIO', verbose_name='Tipo'
    )
    localizacao = models.CharField(max_length=100, blank=True, verbose_name='Localização / Andar')
    ativa = models.BooleanField(default=True, verbose_name='Ativa')

    class Meta:
        verbose_name = 'Sala'
        verbose_name_plural = 'Salas'
        ordering = ['nome']

    def __str__(self):
        return f'{self.nome} ({self.get_tipo_display()})'


class Equipamento(models.Model):
    nome = models.CharField(max_length=120, unique=True, verbose_name='Nome do Equipamento')
    codigo_patrimonio = models.CharField(
        max_length=50, blank=True, verbose_name='Código de Patrimônio'
    )
    sala_padrao = models.ForeignKey(
        Sala,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='equipamentos',
        verbose_name='Sala Padrão',
    )
    disponivel = models.BooleanField(default=True, verbose_name='Disponível para Uso')
    observacoes = models.TextField(blank=True, verbose_name='Observações / Manutenção')

    class Meta:
        verbose_name = 'Equipamento'
        verbose_name_plural = 'Equipamentos'
        ordering = ['nome']

    def __str__(self):
        return self.nome


class Agendamento(models.Model):
    STATUS_CHOICES = [
        ('AGENDADO', 'Agendado'),
        ('CONFIRMADO', 'Confirmado'),
        ('EM_ATENDIMENTO', 'Em Atendimento'),
        ('CONCLUIDO', 'Concluído'),
        ('CANCELADO', 'Cancelado'),
    ]

    paciente = models.ForeignKey(
        Paciente, on_delete=models.CASCADE, related_name='agendamentos', verbose_name='Paciente'
    )
    profissional = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='agendamentos',
        verbose_name='Médico / Especialista Responsável',
    )
    especialidade_motivo = models.CharField(
        max_length=150, verbose_name='Motivo / Especialidade da Consulta'
    )
    sala = models.ForeignKey(
        Sala,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='agendamentos',
        verbose_name='Sala Alocada',
    )
    equipamento = models.ForeignKey(
        Equipamento,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='agendamentos',
        verbose_name='Equipamento Reservado',
    )
    data_hora = models.DateTimeField(verbose_name='Data e Horário')
    duracao_minutos = models.PositiveIntegerField(
        default=30, verbose_name='Duração Estimada (min)'
    )
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default='AGENDADO', verbose_name='Status'
    )
    observacoes_queixas = models.TextField(
        blank=True, verbose_name='Observações e Queixas Prévias'
    )
    valor = models.DecimalField(
        max_digits=10, decimal_places=2, default=150.00, verbose_name='Valor da Consulta (R$)'
    )
    criado_por = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='agendamentos_criados',
    )
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Agendamento'
        verbose_name_plural = 'Agendamentos'
        ordering = ['data_hora']

    def __str__(self):
        data_fmt = timezone.localtime(self.data_hora).strftime('%d/%m/%Y %H:%M')
        return f'{self.paciente.nome_completo} - {data_fmt}'

    @property
    def data_hora_fim(self):
        return self.data_hora + timedelta(minutes=self.duracao_minutos)

    def clean(self):
        super().clean()
        if not self.data_hora:
            return
        if self.duracao_minutos < 10 or self.duracao_minutos > 240:
            raise ValidationError(
                {'duracao_minutos': 'A duração deve estar entre 10 e 240 minutos.'}
            )
        if self.status == 'CANCELADO':
            return

        inicio_novo = self.data_hora
        fim_novo = inicio_novo + timedelta(minutes=self.duracao_minutos)

        # Busca agendamentos no mesmo dia (janela +/- 1 dia) que não estejam cancelados
        janela_inicio = inicio_novo - timedelta(hours=6)
        janela_fim = fim_novo + timedelta(hours=6)
        existentes = Agendamento.objects.filter(
            data_hora__gte=janela_inicio,
            data_hora__lte=janela_fim,
        ).exclude(status='CANCELADO')
        if self.pk:
            existentes = existentes.exclude(pk=self.pk)

        for outro in existentes:
            outro_inicio = outro.data_hora
            outro_fim = outro_inicio + timedelta(minutes=outro.duracao_minutos)
            sobrepoe = inicio_novo < outro_fim and fim_novo > outro_inicio
            if not sobrepoe:
                continue

            if self.profissional_id and outro.profissional_id == self.profissional_id:
                raise ValidationError(
                    'Conflito de agenda: este profissional já possui uma consulta marcada neste horário.'
                )
            if self.sala_id and outro.sala_id == self.sala_id:
                raise ValidationError(
                    f'Conflito de sala: a sala "{self.sala.nome}" já está alocada neste horário.'
                )
            if self.equipamento_id and outro.equipamento_id == self.equipamento_id:
                raise ValidationError(
                    f'Conflito de equipamento: "{self.equipamento.nome}" já está reservado neste horário.'
                )

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class RegistroProntuario(models.Model):
    TIPO_CHOICES = [
        ('ANAMNESE', 'Anamnese / Consulta'),
        ('EVOLUCAO', 'Evolução Clínica'),
        ('PRESCRICAO', 'Prescrição Médica'),
        ('EXAME', 'Solicitação / Resultado de Exame'),
        ('ATESTADO', 'Atestado / Encaminhamento'),
    ]

    paciente = models.ForeignKey(
        Paciente, on_delete=models.CASCADE, related_name='prontuarios', verbose_name='Paciente'
    )
    agendamento = models.ForeignKey(
        Agendamento,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='prontuarios',
        verbose_name='Consulta Vinculada',
    )
    profissional = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='prontuarios_registrados',
        verbose_name='Profissional Responsável',
    )
    tipo = models.CharField(
        max_length=15, choices=TIPO_CHOICES, default='ANAMNESE', verbose_name='Tipo de Registro'
    )
    queixa_principal = models.CharField(max_length=200, verbose_name='Queixa Principal / Título')
    anamnese_descricao = models.TextField(verbose_name='Descrição Clínica / Anamnese')
    conduta_observacoes = models.TextField(
        blank=True, verbose_name='Conduta, Exames e Orientações'
    )
    doencas_diagnosticadas = models.ManyToManyField(
        Doenca,
        blank=True,
        related_name='prontuarios',
        verbose_name='Doenças / Diagnósticos Identificados',
    )
    medicamentos_prescritos = models.ManyToManyField(
        Medicamento,
        blank=True,
        related_name='prontuarios',
        verbose_name='Medicamentos Prescritos',
    )
    posologia_prescricao = models.TextField(
        blank=True, verbose_name='Posologia e Instruções da Prescrição'
    )
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Registro de Prontuário (PEP)'
        verbose_name_plural = 'Registros de Prontuário (PEP)'
        ordering = ['-criado_em']

    def __str__(self):
        return f'{self.get_tipo_display()} - {self.paciente.nome_completo}'


class Lembrete(models.Model):
    CANAL_CHOICES = [
        ('WHATSAPP', 'WhatsApp'),
        ('SMS', 'SMS'),
        ('EMAIL', 'E-mail'),
    ]

    STATUS_CHOICES = [
        ('PENDENTE', 'Pendente'),
        ('ENVIADO', 'Enviado'),
        ('FALHA', 'Falha'),
    ]

    agendamento = models.ForeignKey(
        Agendamento, on_delete=models.CASCADE, related_name='lembretes', verbose_name='Consulta'
    )
    canal = models.CharField(
        max_length=15, choices=CANAL_CHOICES, default='WHATSAPP', verbose_name='Canal'
    )
    programado_para = models.DateTimeField(verbose_name='Programado Para')
    enviado_em = models.DateTimeField(null=True, blank=True, verbose_name='Enviado Em')
    status = models.CharField(
        max_length=15, choices=STATUS_CHOICES, default='PENDENTE', verbose_name='Status'
    )
    mensagem = models.TextField(verbose_name='Mensagem')

    class Meta:
        verbose_name = 'Lembrete Automático'
        verbose_name_plural = 'Lembretes Automáticos'
        ordering = ['-programado_para']

    def __str__(self):
        return f'{self.get_canal_display()} - {self.agendamento.paciente.nome_completo}'


class LancamentoFinanceiro(models.Model):
    TIPO_CHOICES = [
        ('RECEITA', 'Receita'),
        ('DESPESA', 'Despesa'),
    ]

    CATEGORIA_RECEITA_CHOICES = [
        ('CONSULTA', 'Consultas Médicas'),
        ('EXAME_PROCEDIMENTO', 'Exames e Procedimentos'),
        ('FISIOTERAPIA', 'Fisioterapia e Terapias'),
        ('CONVENIO_REPASSE', 'Repasse de Convênios'),
        ('OUTRA_RECEITA', 'Outras Receitas'),
    ]

    CATEGORIA_DESPESA_CHOICES = [
        ('PESSOAL', 'Pessoal e Repasse Profissional'),
        ('INFRAESTRUTURA', 'Infraestrutura (Aluguel / Energia / Água)'),
        ('INSUMOS', 'Insumos e Materiais Clínicos'),
        ('EQUIPAMENTOS', 'Equipamentos e Manutenção'),
        ('ADMINISTRATIVO', 'Administrativo, Software e Impostos'),
        ('OUTRA_DESPESA', 'Outras Despesas'),
    ]

    CATEGORIA_CHOICES = CATEGORIA_RECEITA_CHOICES + CATEGORIA_DESPESA_CHOICES

    FORMA_CHOICES = [
        ('PIX', 'PIX'),
        ('CARTAO_CREDITO', 'Cartão de Crédito'),
        ('CARTAO_DEBITO', 'Cartão de Débito'),
        ('DINHEIRO', 'Dinheiro'),
        ('CONVENIO', 'Convênio'),
        ('TRANSFERENCIA', 'Transferência / Boleto'),
    ]

    STATUS_CHOICES = [
        ('PENDENTE', 'Pendente'),
        ('PAGO', 'Pago'),
        ('CANCELADO', 'Cancelado'),
    ]

    agendamento = models.OneToOneField(
        Agendamento,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='financeiro',
        verbose_name='Agendamento Vinculado',
    )
    paciente = models.ForeignKey(
        Paciente,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='lancamentos',
        verbose_name='Paciente',
    )
    descricao = models.CharField(max_length=200, verbose_name='Descrição')
    tipo = models.CharField(
        max_length=10, choices=TIPO_CHOICES, default='RECEITA', verbose_name='Tipo'
    )
    categoria = models.CharField(
        max_length=25,
        choices=CATEGORIA_CHOICES,
        default='CONSULTA',
        verbose_name='Categoria Financeira',
    )
    valor = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='Valor (R$)')
    forma_pagamento = models.CharField(
        max_length=20, choices=FORMA_CHOICES, default='PIX', verbose_name='Forma de Pagamento'
    )
    status = models.CharField(
        max_length=15, choices=STATUS_CHOICES, default='PENDENTE', verbose_name='Status'
    )
    data_vencimento = models.DateField(default=date.today, verbose_name='Data de Vencimento / Referência')
    data_pagamento = models.DateField(null=True, blank=True, verbose_name='Data de Pagamento')
    observacoes = models.TextField(blank=True, verbose_name='Observações / Comprovante')
    registrado_por = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='Registrado Por'
    )
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Lançamento Financeiro'
        verbose_name_plural = 'Lançamentos Financeiros'
        ordering = ['-data_vencimento', '-criado_em']

    def __str__(self):
        return f'{self.descricao} - R$ {self.valor}'

    @property
    def esta_atrasado(self):
        return self.status == 'PENDENTE' and self.data_vencimento < timezone.localdate()

    @property
    def dias_atraso(self):
        if not self.esta_atrasado:
            return 0
        return (timezone.localdate() - self.data_vencimento).days

    @property
    def prazo_recebimento_dias(self):
        if self.status == 'PAGO' and self.data_pagamento and self.data_vencimento:
            return (self.data_pagamento - self.data_vencimento).days
        return None


class LogAuditoria(models.Model):
    usuario = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='Usuário'
    )
    acao = models.CharField(max_length=80, verbose_name='Ação')
    detalhes = models.TextField(verbose_name='Detalhes')
    ip = models.GenericIPAddressField(null=True, blank=True, verbose_name='Endereço IP')
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Log de Auditoria (LGPD)'
        verbose_name_plural = 'Logs de Auditoria (LGPD)'
        ordering = ['-criado_em']

    def __str__(self):
        return f'{self.acao} - {self.usuario}'


class AnexoBase(models.Model):
    titulo = models.CharField(max_length=150, verbose_name='Título do Arquivo')
    descricao = models.TextField(blank=True, verbose_name='Descrição / Observações')
    enviado_por = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name='Enviado Por',
    )
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        abstract = True
        ordering = ['-criado_em']

    @property
    def nome_arquivo(self):
        return os.path.basename(self.arquivo.name) if self.arquivo else ''

    @property
    def extensao(self):
        return os.path.splitext(self.nome_arquivo)[1].lower()

    @property
    def is_pdf(self):
        return self.extensao == '.pdf'

    @property
    def is_imagem(self):
        return self.extensao in {'.png', '.jpg', '.jpeg', '.gif', '.webp'}

    @property
    def content_type(self):
        tipo, _ = mimetypes.guess_type(self.nome_arquivo)
        if tipo:
            return tipo
        return 'application/pdf' if self.is_pdf else 'application/octet-stream'

    @property
    def tamanho_formatado(self):
        try:
            tamanho = self.arquivo.size
        except (OSError, ValueError):
            return '—'
        if tamanho < 1024:
            return f'{tamanho} B'
        if tamanho < 1024 * 1024:
            return f'{tamanho / 1024:.1f} KB'
        return f'{tamanho / (1024 * 1024):.2f} MB'


class AnexoPaciente(AnexoBase):
    CATEGORIA_CHOICES = [
        ('EXAME', 'Exame / Laudo'),
        ('RECEITA', 'Receita / Prescrição'),
        ('IMAGEM_CLINICA', 'Imagem Clínica'),
        ('DOCUMENTO', 'Documento Pessoal'),
        ('OUTRO', 'Outro'),
    ]

    paciente = models.ForeignKey(
        Paciente, on_delete=models.CASCADE, related_name='anexos', verbose_name='Paciente'
    )
    categoria = models.CharField(
        max_length=20, choices=CATEGORIA_CHOICES, default='EXAME', verbose_name='Categoria'
    )
    arquivo = models.FileField(
        upload_to='anexos/pacientes/%Y/%m/',
        validators=[validar_arquivo_pdf_ou_imagem],
        verbose_name='Arquivo (PDF ou Imagem)',
    )

    class Meta:
        verbose_name = 'Anexo do Paciente'
        verbose_name_plural = 'Anexos dos Pacientes'
        ordering = ['-criado_em']

    def __str__(self):
        return f'{self.titulo} ({self.paciente.nome_completo})'


class AnexoUsuario(AnexoBase):
    CATEGORIA_CHOICES = [
        ('FOTO_PERFIL', 'Foto de Perfil'),
        ('REGISTRO_CONSELHO', 'Registro Profissional (CRM/CREFITO)'),
        ('CERTIFICADO', 'Certificado / Diploma'),
        ('DOCUMENTO', 'Documento'),
        ('OUTRO', 'Outro'),
    ]

    perfil = models.ForeignKey(
        PerfilUsuario,
        on_delete=models.CASCADE,
        related_name='anexos',
        verbose_name='Perfil do Usuário',
    )
    categoria = models.CharField(
        max_length=20, choices=CATEGORIA_CHOICES, default='DOCUMENTO', verbose_name='Categoria'
    )
    arquivo = models.FileField(
        upload_to='anexos/usuarios/%Y/%m/',
        validators=[validar_arquivo_pdf_ou_imagem],
        verbose_name='Arquivo (PDF ou Imagem)',
    )

    class Meta:
        verbose_name = 'Anexo do Perfil de Usuário'
        verbose_name_plural = 'Anexos dos Perfis de Usuários'
        ordering = ['-criado_em']

    def __str__(self):
        return f'{self.titulo} ({self.perfil.user.username})'

