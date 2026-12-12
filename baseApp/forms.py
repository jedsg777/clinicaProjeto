from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password

from .models import (
    Agendamento,
    AnexoPaciente,
    AnexoUsuario,
    Doenca,
    Equipamento,
    LancamentoFinanceiro,
    Lembrete,
    Medicamento,
    Paciente,
    PerfilUsuario,
    RegistroProntuario,
    Sala,
    Tag,
)
from .validators import formatar_cpf, validar_cpf


class MaterialFormMixin:
    """Aplica classes Material UI consistentes a todos os campos do formulário."""

    def _aplicar_estilos(self):
        for field_name, field in self.fields.items():
            widget = field.widget
            if isinstance(widget, forms.CheckboxSelectMultiple):
                widget.attrs['class'] = 'mf-check-grid'
            elif isinstance(widget, forms.CheckboxInput):
                widget.attrs['class'] = 'mf-checkbox'
            elif isinstance(widget, forms.Select):
                widget.attrs['class'] = 'mf-input mf-select'
            elif isinstance(widget, forms.Textarea):
                widget.attrs['class'] = 'mf-input mf-textarea'
                widget.attrs.setdefault('rows', 3)
            else:
                widget.attrs['class'] = 'mf-input'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._aplicar_estilos()


class LoginForm(MaterialFormMixin, AuthenticationForm):
    username = forms.CharField(
        label='Usuário',
        widget=forms.TextInput(attrs={'placeholder': 'Digite seu usuário', 'autofocus': True}),
    )
    password = forms.CharField(
        label='Senha',
        widget=forms.PasswordInput(attrs={'placeholder': 'Digite sua senha'}),
    )


class UsuarioCreateForm(MaterialFormMixin, forms.Form):
    username = forms.CharField(
        max_length=150,
        label='Nome de Usuário (Login)',
        widget=forms.TextInput(attrs={'placeholder': 'Ex: dra.juliana'}),
    )
    first_name = forms.CharField(
        max_length=150,
        label='Nome',
        widget=forms.TextInput(attrs={'placeholder': 'Ex: Dra. Juliana'}),
    )
    last_name = forms.CharField(
        max_length=150,
        label='Sobrenome',
        widget=forms.TextInput(attrs={'placeholder': 'Ex: Costa'}),
    )
    email = forms.EmailField(
        required=False,
        label='E-mail',
        widget=forms.EmailInput(attrs={'placeholder': 'juliana@medflow.local'}),
    )
    cargo = forms.ChoiceField(
        choices=PerfilUsuario.CARGO_CHOICES,
        label='Perfil de Acesso / Cargo',
    )
    especialidade = forms.CharField(
        max_length=120,
        required=False,
        label='Especialidade',
        widget=forms.TextInput(attrs={'placeholder': 'Ex: Cardiologia, Clínica Geral...'}),
    )
    registro_conselho = forms.CharField(
        max_length=50,
        required=False,
        label='Registro Profissional (CRM / CREFITO)',
        widget=forms.TextInput(attrs={'placeholder': 'Ex: CRM/RN 4521'}),
    )
    telefone = forms.CharField(
        max_length=25,
        required=False,
        label='Telefone',
        widget=forms.TextInput(attrs={'placeholder': '(84) 99999-0000'}),
    )
    password = forms.CharField(
        label='Senha',
        widget=forms.PasswordInput(attrs={'placeholder': 'Mínimo 8 caracteres'}),
    )
    password_confirm = forms.CharField(
        label='Confirmar Senha',
        widget=forms.PasswordInput(attrs={'placeholder': 'Repita a senha'}),
    )

    def clean_username(self):
        username = self.cleaned_data['username'].strip()
        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError('Este nome de usuário já está em uso.')
        return username

    def clean(self):
        cleaned = super().clean()
        senha = cleaned.get('password')
        confirmacao = cleaned.get('password_confirm')
        if senha and confirmacao and senha != confirmacao:
            self.add_error('password_confirm', 'As senhas não conferem.')
        if senha:
            validate_password(senha)
        return cleaned

    def save(self):
        user = User.objects.create_user(
            username=self.cleaned_data['username'],
            email=self.cleaned_data.get('email', ''),
            password=self.cleaned_data['password'],
            first_name=self.cleaned_data['first_name'],
            last_name=self.cleaned_data['last_name'],
            is_staff=(self.cleaned_data['cargo'] == 'ADMIN'),
        )
        PerfilUsuario.objects.create(
            user=user,
            cargo=self.cleaned_data['cargo'],
            especialidade=self.cleaned_data.get('especialidade', ''),
            registro_conselho=self.cleaned_data.get('registro_conselho', ''),
            telefone=self.cleaned_data.get('telefone', ''),
        )
        return user


class UsuarioEditForm(MaterialFormMixin, forms.Form):
    first_name = forms.CharField(max_length=150, label='Nome')
    last_name = forms.CharField(max_length=150, label='Sobrenome')
    email = forms.EmailField(required=False, label='E-mail')
    cargo = forms.ChoiceField(
        choices=PerfilUsuario.CARGO_CHOICES, label='Perfil de Acesso / Cargo'
    )
    especialidade = forms.CharField(max_length=120, required=False, label='Especialidade')
    registro_conselho = forms.CharField(
        max_length=50, required=False, label='Registro Profissional (CRM / CREFITO)'
    )
    telefone = forms.CharField(max_length=25, required=False, label='Telefone')
    is_active = forms.BooleanField(required=False, label='Usuário Ativo')
    nova_senha = forms.CharField(
        required=False,
        label='Nova Senha (opcional)',
        widget=forms.PasswordInput(attrs={'placeholder': 'Deixe em branco para manter a atual'}),
    )

    def clean_nova_senha(self):
        senha = self.cleaned_data.get('nova_senha')
        if senha:
            validate_password(senha)
        return senha


class TagForm(MaterialFormMixin, forms.ModelForm):
    class Meta:
        model = Tag
        fields = ['nome', 'cor', 'descricao']
        widgets = {
            'nome': forms.TextInput(attrs={'placeholder': 'Ex: Hipertenso, Diabético, Gestante'}),
            'descricao': forms.Textarea(
                attrs={'placeholder': 'Descrição opcional da tag clínica...'}
            ),
        }


class DoencaForm(MaterialFormMixin, forms.ModelForm):
    class Meta:
        model = Doenca
        fields = ['nome', 'cid_10', 'gravidade', 'descricao']
        widgets = {
            'nome': forms.TextInput(attrs={'placeholder': 'Ex: Hipertensão Arterial Sistêmica'}),
            'cid_10': forms.TextInput(attrs={'placeholder': 'Ex: I10'}),
            'descricao': forms.Textarea(
                attrs={'placeholder': 'Notas clínicas e orientações sobre a doença...'}
            ),
        }


class MedicamentoForm(MaterialFormMixin, forms.ModelForm):
    class Meta:
        model = Medicamento
        fields = [
            'nome',
            'principio_ativo',
            'dosagem',
            'forma_farmaceutica',
            'contraindicacoes',
            'descricao',
        ]
        widgets = {
            'nome': forms.TextInput(attrs={'placeholder': 'Ex: Losartana Potássica'}),
            'principio_ativo': forms.TextInput(attrs={'placeholder': 'Ex: Losartana'}),
            'dosagem': forms.TextInput(attrs={'placeholder': 'Ex: 50mg'}),
            'contraindicacoes': forms.Textarea(
                attrs={'placeholder': 'Ex: Gestantes, alergia ao princípio ativo...'}
            ),
            'descricao': forms.Textarea(
                attrs={'placeholder': 'Indicação terapêutica e observações...'}
            ),
        }


class PacienteForm(MaterialFormMixin, forms.ModelForm):
    class Meta:
        model = Paciente
        fields = [
            'nome_completo',
            'cpf',
            'data_nascimento',
            'telefone',
            'email',
            'endereco',
            'convenio',
            'tipo_sanguineo',
            'alergias',
            'descricao',
            'tags',
            'doencas',
            'medicamentos_continuos',
        ]
        widgets = {
            'nome_completo': forms.TextInput(attrs={'placeholder': 'Nome completo do paciente'}),
            'cpf': forms.TextInput(attrs={'placeholder': '000.000.000-00'}),
            'data_nascimento': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
            'telefone': forms.TextInput(attrs={'placeholder': '(84) 99999-9999'}),
            'email': forms.EmailInput(attrs={'placeholder': 'paciente@exemplo.com'}),
            'endereco': forms.TextInput(attrs={'placeholder': 'Rua, número, bairro, cidade'}),
            'convenio': forms.TextInput(attrs={'placeholder': 'Particular, Unimed, SUS...'}),
            'alergias': forms.Textarea(
                attrs={'placeholder': 'Liste alergias a medicamentos, alimentos ou substâncias...'}
            ),
            'descricao': forms.Textarea(
                attrs={
                    'placeholder': 'Resumo clínico, perfil do paciente, histórico relevante e observações...'
                }
            ),
            'tags': forms.CheckboxSelectMultiple(),
            'doencas': forms.CheckboxSelectMultiple(),
            'medicamentos_continuos': forms.CheckboxSelectMultiple(),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['data_nascimento'].input_formats = ['%Y-%m-%d', '%d/%m/%Y']

    def clean_cpf(self):
        cpf = self.cleaned_data.get('cpf', '')
        validar_cpf(cpf)
        cpf_fmt = formatar_cpf(cpf)
        qs = Paciente.objects.filter(cpf=cpf_fmt)
        if self.instance and self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError('Já existe um paciente cadastrado com este CPF.')
        return cpf_fmt


class PacientePerfilClinicoForm(MaterialFormMixin, forms.ModelForm):
    """Edição rápida de descrição, tags (ex: Hipertenso), doenças e medicamentos no perfil."""

    class Meta:
        model = Paciente
        fields = ['descricao', 'alergias', 'tags', 'doencas', 'medicamentos_continuos']
        widgets = {
            'descricao': forms.Textarea(
                attrs={
                    'rows': 4,
                    'placeholder': 'Descrição clínica editável do paciente...',
                }
            ),
            'alergias': forms.Textarea(attrs={'rows': 2, 'placeholder': 'Alergias conhecidas...'}),
            'tags': forms.CheckboxSelectMultiple(),
            'doencas': forms.CheckboxSelectMultiple(),
            'medicamentos_continuos': forms.CheckboxSelectMultiple(),
        }


class SalaForm(MaterialFormMixin, forms.ModelForm):
    class Meta:
        model = Sala
        fields = ['nome', 'tipo', 'localizacao', 'ativa']
        widgets = {
            'nome': forms.TextInput(attrs={'placeholder': 'Ex: Consultório 01'}),
            'localizacao': forms.TextInput(attrs={'placeholder': 'Ex: Térreo - Ala A'}),
        }


class EquipamentoForm(MaterialFormMixin, forms.ModelForm):
    class Meta:
        model = Equipamento
        fields = ['nome', 'codigo_patrimonio', 'sala_padrao', 'disponivel', 'observacoes']
        widgets = {
            'nome': forms.TextInput(attrs={'placeholder': 'Ex: Eletrocardiógrafo Digital'}),
            'codigo_patrimonio': forms.TextInput(attrs={'placeholder': 'Ex: EQ-2026-01'}),
            'observacoes': forms.Textarea(attrs={'placeholder': 'Detalhes técnicos ou manutenção...'}),
        }


class AgendamentoForm(MaterialFormMixin, forms.ModelForm):
    class Meta:
        model = Agendamento
        fields = [
            'paciente',
            'profissional',
            'especialidade_motivo',
            'sala',
            'equipamento',
            'data_hora',
            'duracao_minutos',
            'status',
            'valor',
            'observacoes_queixas',
        ]
        widgets = {
            'especialidade_motivo': forms.TextInput(
                attrs={'placeholder': 'Ex: Consulta de Rotina, Check-up, Cardiologia...'}
            ),
            'data_hora': forms.DateTimeInput(
                attrs={'type': 'datetime-local'}, format='%Y-%m-%dT%H:%M'
            ),
            'duracao_minutos': forms.NumberInput(attrs={'min': 10, 'max': 240, 'step': 5}),
            'valor': forms.NumberInput(attrs={'step': '0.01', 'min': '0'}),
            'observacoes_queixas': forms.Textarea(
                attrs={'placeholder': 'Observações prévias para a consulta...'}
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['data_hora'].input_formats = ['%Y-%m-%dT%H:%M', '%Y-%m-%d %H:%M']
        self.fields['sala'].queryset = Sala.objects.filter(ativa=True)
        self.fields['equipamento'].queryset = Equipamento.objects.filter(disponivel=True)
        self.fields['sala'].required = False
        self.fields['equipamento'].required = False
        self.fields['profissional'].queryset = User.objects.filter(is_active=True).order_by(
            'first_name', 'username'
        )
        self.fields['profissional'].label_from_instance = self._label_profissional

    @staticmethod
    def _label_profissional(user):
        nome = user.get_full_name() or user.username
        perfil = getattr(user, 'perfil', None)
        if perfil and perfil.especialidade:
            return f'{nome} - {perfil.especialidade}'
        return nome


class RegistroProntuarioForm(MaterialFormMixin, forms.ModelForm):
    class Meta:
        model = RegistroProntuario
        fields = [
            'tipo',
            'queixa_principal',
            'anamnese_descricao',
            'doencas_diagnosticadas',
            'medicamentos_prescritos',
            'posologia_prescricao',
            'conduta_observacoes',
        ]
        widgets = {
            'queixa_principal': forms.TextInput(
                attrs={'placeholder': 'Ex: Cefaleia persistente, Acompanhamento de HAS...'}
            ),
            'anamnese_descricao': forms.Textarea(
                attrs={'rows': 4, 'placeholder': 'Histórico clínico, exame físico e evolução...'}
            ),
            'posologia_prescricao': forms.Textarea(
                attrs={'rows': 3, 'placeholder': 'Ex: Losartana 50mg - 1 comprimido ao dia pela manhã...'}
            ),
            'conduta_observacoes': forms.Textarea(
                attrs={'rows': 3, 'placeholder': 'Exames solicitados, retorno, orientações...'}
            ),
            'doencas_diagnosticadas': forms.CheckboxSelectMultiple(),
            'medicamentos_prescritos': forms.CheckboxSelectMultiple(),
        }


class LancamentoFinanceiroForm(MaterialFormMixin, forms.ModelForm):
    class Meta:
        model = LancamentoFinanceiro
        fields = [
            'paciente',
            'descricao',
            'tipo',
            'categoria',
            'valor',
            'forma_pagamento',
            'status',
            'data_vencimento',
            'data_pagamento',
            'observacoes',
        ]
        widgets = {
            'descricao': forms.TextInput(
                attrs={'placeholder': 'Ex: Consulta Cardiologia, Aluguel da clínica, Insumos...'}
            ),
            'valor': forms.NumberInput(attrs={'step': '0.01', 'min': '0'}),
            'data_vencimento': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
            'data_pagamento': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
            'observacoes': forms.Textarea(
                attrs={
                    'rows': 2,
                    'placeholder': 'Número de NF, recibo, lote de convênio ou observações internas...',
                }
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['data_vencimento'].input_formats = ['%Y-%m-%d', '%d/%m/%Y']
        self.fields['data_pagamento'].input_formats = ['%Y-%m-%d', '%d/%m/%Y']
        self.fields['paciente'].required = False
        self.fields['categoria'].required = False
        self.fields['data_pagamento'].required = False
        self.fields['observacoes'].required = False
        self.fields['categoria'].choices = [
            ('Receitas', LancamentoFinanceiro.CATEGORIA_RECEITA_CHOICES),
            ('Despesas', LancamentoFinanceiro.CATEGORIA_DESPESA_CHOICES),
        ]

    def clean(self):
        cleaned = super().clean()
        tipo = cleaned.get('tipo') or 'RECEITA'
        categoria = cleaned.get('categoria')
        if not categoria:
            cleaned['categoria'] = 'CONSULTA' if tipo == 'RECEITA' else 'OUTRA_DESPESA'
        return cleaned


class AnexoPacienteForm(MaterialFormMixin, forms.ModelForm):
    class Meta:
        model = AnexoPaciente
        fields = ['titulo', 'categoria', 'arquivo', 'descricao']
        widgets = {
            'titulo': forms.TextInput(
                attrs={'placeholder': 'Ex: Hemograma Completo, Raio-X Tórax, Receita...'}
            ),
            'arquivo': forms.ClearableFileInput(
                attrs={'accept': '.pdf,image/png,image/jpeg,image/webp,image/gif'}
            ),
            'descricao': forms.Textarea(
                attrs={'rows': 2, 'placeholder': 'Observações opcionais sobre o documento...'}
            ),
        }


class AnexoUsuarioForm(MaterialFormMixin, forms.ModelForm):
    class Meta:
        model = AnexoUsuario
        fields = ['titulo', 'categoria', 'arquivo', 'descricao']
        widgets = {
            'titulo': forms.TextInput(
                attrs={'placeholder': 'Ex: Foto de Perfil, Cópia CRM, Certificado...'}
            ),
            'arquivo': forms.ClearableFileInput(
                attrs={'accept': '.pdf,image/png,image/jpeg,image/webp,image/gif'}
            ),
            'descricao': forms.Textarea(
                attrs={'rows': 2, 'placeholder': 'Observações opcionais sobre o arquivo...'}
            ),
        }

