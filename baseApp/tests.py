from datetime import date, timedelta
from decimal import Decimal
import tempfile

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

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
    PerfilUsuario,
    RegistroProntuario,
    Sala,
    Tag,
)
from .validators import formatar_cpf, mascarar_cpf, validar_cpf


class MedFlowTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username='admin_test',
            password='Password@1234',
            first_name='Admin',
            last_name='Clinica',
            is_staff=True,
            is_superuser=True,
        )
        PerfilUsuario.objects.create(user=self.admin, cargo='ADMIN')

        self.medico = User.objects.create_user(
            username='medico_test',
            password='Password@1234',
            first_name='Dra. Ana',
            last_name='Médica',
        )
        PerfilUsuario.objects.create(
            user=self.medico, cargo='MEDICO', especialidade='Cardiologia'
        )

        self.recepcao = User.objects.create_user(
            username='recep_test',
            password='Password@1234',
            first_name='João',
            last_name='Recepção',
        )
        PerfilUsuario.objects.create(user=self.recepcao, cargo='RECEPCIONISTA')

        self.tag_hipertenso = Tag.objects.create(nome='Hipertenso', cor='amber')
        self.doenca_has = Doenca.objects.create(
            nome='Hipertensão Arterial', cid_10='I10', gravidade='CRONICA'
        )
        self.med_losartana = Medicamento.objects.create(
            nome='Losartana', dosagem='50mg', forma_farmaceutica='COMPRIMIDO'
        )
        self.sala1 = Sala.objects.create(nome='Consultório 01', tipo='CONSULTORIO')
        self.equip1 = Equipamento.objects.create(nome='ECG Digital', sala_padrao=self.sala1)

        self.paciente = Paciente.objects.create(
            nome_completo='Maria da Silva',
            cpf='52998224725',
            data_nascimento=date(1985, 5, 20),
            telefone='(84) 99999-1111',
            email='maria@exemplo.com',
            descricao='Descrição inicial da paciente.',
        )
        self.paciente.tags.add(self.tag_hipertenso)

    # 1. Validação e Proteção LGPD de CPF
    def test_validacao_e_mascara_cpf(self):
        validar_cpf('529.982.247-25')
        self.assertEqual(formatar_cpf('52998224725'), '529.982.247-25')
        self.assertEqual(mascarar_cpf('529.982.247-25'), '***.982.247-**')
        with self.assertRaises(ValidationError):
            validar_cpf('111.111.111-11')
        with self.assertRaises(ValidationError):
            validar_cpf('529.982.247-00')

    # 2. Autenticação obrigatória
    def test_acesso_anonimo_redireciona_para_login(self):
        resp = self.client.get(reverse('painel'))
        self.assertEqual(resp.status_code, 302)
        self.assertIn('/entrar/', resp.url)

        resp_pac = self.client.get(reverse('pacientes_lista'))
        self.assertEqual(resp_pac.status_code, 302)

    # 3. Controle de Permissões (RBAC)
    def test_recepcionista_nao_acessa_usuarios_nem_cria_prontuario(self):
        self.client.login(username='recep_test', password='Password@1234')
        resp_users = self.client.get(reverse('usuarios_lista'))
        self.assertEqual(resp_users.status_code, 302)
        self.assertEqual(resp_users.url, reverse('painel'))

        resp_pep = self.client.post(
            reverse('prontuario_criar', args=[self.paciente.pk]),
            {
                'tipo': 'ANAMNESE',
                'queixa_principal': 'Teste',
                'anamnese_descricao': 'Tentativa sem permissão',
            },
        )
        self.assertEqual(resp_pep.status_code, 302)
        self.assertEqual(RegistroProntuario.objects.count(), 0)

    def test_medico_pode_criar_prontuario(self):
        self.client.login(username='medico_test', password='Password@1234')
        resp = self.client.post(
            reverse('prontuario_criar', args=[self.paciente.pk]),
            {
                'tipo': 'ANAMNESE',
                'queixa_principal': 'Pressão elevada',
                'anamnese_descricao': 'PA 150x95 mmHg.',
                'doencas_diagnosticadas': [self.doenca_has.pk],
                'medicamentos_prescritos': [self.med_losartana.pk],
                'posologia_prescricao': '1 comp ao dia',
            },
        )
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(RegistroProntuario.objects.count(), 1)
        self.assertIn(self.doenca_has, self.paciente.doencas.all())

    # 4. Proteção CSRF ativa (incluindo login atrás de proxy reverso HTTPS em deploy)
    def test_csrf_obrigatorio_em_post(self):
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.login(username='admin_test', password='Password@1234')
        resp = csrf_client.post(
            reverse('tag_nova'),
            {'nome': 'SemCSRF', 'cor': 'red'},
        )
        self.assertEqual(resp.status_code, 403)

    @override_settings(
        ALLOWED_HOSTS=['127.0.0.1', 'localhost', 'testserver', 'medflow.example.com'],
        CSRF_TRUSTED_ORIGINS=['https://medflow.example.com'],
    )
    def test_login_admin_e_painel_com_csrf_em_deploy_https_proxy(self):
        csrf_client = Client(enforce_csrf_checks=True)
        proxy_headers = {
            'HTTP_HOST': 'medflow.example.com',
            'HTTP_X_FORWARDED_PROTO': 'https',
            'HTTP_ORIGIN': 'https://medflow.example.com',
        }

        # Login no MedFlow (/entrar/) com conta admin via proxy HTTPS
        get_login = csrf_client.get(reverse('login'), **proxy_headers)
        self.assertEqual(get_login.status_code, 200)
        token = csrf_client.cookies['csrftoken'].value
        post_login = csrf_client.post(
            reverse('login'),
            {'username': 'admin_test', 'password': 'Password@1234', 'csrfmiddlewaretoken': token},
            HTTP_REFERER='https://medflow.example.com/entrar/',
            **proxy_headers,
        )
        self.assertEqual(post_login.status_code, 302)
        self.assertEqual(post_login.url, reverse('painel'))

        # Login no Django Admin (/admin/login/) com conta admin via proxy HTTPS
        admin_client = Client(enforce_csrf_checks=True)
        get_admin = admin_client.get('/admin/login/?next=/admin/', **proxy_headers)
        self.assertEqual(get_admin.status_code, 200)
        admin_token = admin_client.cookies['csrftoken'].value
        post_admin = admin_client.post(
            '/admin/login/',
            {
                'username': 'admin_test',
                'password': 'Password@1234',
                'next': '/admin/',
                'csrfmiddlewaretoken': admin_token,
            },
            HTTP_REFERER='https://medflow.example.com/admin/login/?next=/admin/',
            **proxy_headers,
        )
        self.assertEqual(post_admin.status_code, 302)
        self.assertEqual(post_admin.url, '/admin/')

        # Mesmo sem X-Forwarded-Proto, CSRF_TRUSTED_ORIGINS autoriza o login
        no_proto_client = Client(enforce_csrf_checks=True)
        no_proto_headers = {
            'HTTP_HOST': 'medflow.example.com',
            'HTTP_ORIGIN': 'https://medflow.example.com',
        }
        get_np = no_proto_client.get(reverse('login'), **no_proto_headers)
        self.assertEqual(get_np.status_code, 200)
        np_token = no_proto_client.cookies['csrftoken'].value
        post_np = no_proto_client.post(
            reverse('login'),
            {'username': 'admin_test', 'password': 'Password@1234', 'csrfmiddlewaretoken': np_token},
            **no_proto_headers,
        )
        self.assertEqual(post_np.status_code, 302)
        self.assertEqual(post_np.url, reverse('painel'))

    # 5. Edição de Descrição e Tags (ex: Hipertenso) no perfil do paciente
    def test_editar_descricao_e_tags_paciente(self):
        self.client.login(username='medico_test', password='Password@1234')
        resp = self.client.post(
            reverse('paciente_adicionar_tag_rapida', args=[self.paciente.pk]),
            {'nome': 'Gestante', 'cor': 'purple'},
        )
        self.assertEqual(resp.status_code, 302)
        self.assertTrue(self.paciente.tags.filter(nome='Gestante').exists())

        resp2 = self.client.post(
            reverse('paciente_atualizar_clinico', args=[self.paciente.pk]),
            {
                'descricao': 'Descrição clínica atualizada com sucesso.',
                'alergias': 'Penicilina',
                'tags': [self.tag_hipertenso.pk],
                'doencas': [self.doenca_has.pk],
                'medicamentos_continuos': [self.med_losartana.pk],
            },
        )
        self.assertEqual(resp2.status_code, 302)
        self.paciente.refresh_from_db()
        self.assertEqual(self.paciente.descricao, 'Descrição clínica atualizada com sucesso.')
        self.assertEqual(self.paciente.alergias, 'Penicilina')

    # 6. Auditoria LGPD ao revelar CPF completo
    def test_revelar_cpf_gera_log_auditoria(self):
        self.client.login(username='medico_test', password='Password@1234')
        resp = self.client.get(reverse('paciente_detalhe', args=[self.paciente.pk]) + '?ver_cpf=1')
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, '529.982.247-25')
        self.assertTrue(LogAuditoria.objects.filter(acao='VISUALIZOU_CPF').exists())

    # 7. Admin pode cadastrar novo usuário
    def test_admin_cria_novo_usuario(self):
        self.client.login(username='admin_test', password='Password@1234')
        resp = self.client.post(
            reverse('usuario_novo'),
            {
                'username': 'fisio.lucas',
                'first_name': 'Lucas',
                'last_name': 'Fisioterapeuta',
                'email': 'lucas@medflow.local',
                'cargo': 'FISIOTERAPEUTA',
                'especialidade': 'Ortopedia',
                'registro_conselho': 'CREFITO 9981',
                'password': 'SenhaForte@2026',
                'password_confirm': 'SenhaForte@2026',
            },
        )
        self.assertEqual(resp.status_code, 302)
        u = User.objects.get(username='fisio.lucas')
        self.assertEqual(u.perfil.cargo, 'FISIOTERAPEUTA')

    # 8. Bloqueio de duplo agendamento de Profissional, Sala e Equipamento
    def test_bloqueio_conflito_agendamento(self):
        horario = timezone.now() + timedelta(days=1)
        Agendamento.objects.create(
            paciente=self.paciente,
            profissional=self.medico,
            especialidade_motivo='Cardiologia',
            sala=self.sala1,
            equipamento=self.equip1,
            data_hora=horario,
            duracao_minutos=30,
            status='CONFIRMADO',
            valor=Decimal('200.00'),
        )

        # Mesmo profissional em horário sobreposto
        with self.assertRaises(ValidationError):
            Agendamento.objects.create(
                paciente=self.paciente,
                profissional=self.medico,
                especialidade_motivo='Retorno',
                data_hora=horario + timedelta(minutes=15),
                duracao_minutos=30,
            )

        # Mesmo horário, outro profissional, mas mesma sala
        with self.assertRaises(ValidationError):
            Agendamento.objects.create(
                paciente=self.paciente,
                profissional=self.admin,
                especialidade_motivo='Avaliação',
                sala=self.sala1,
                data_hora=horario + timedelta(minutes=10),
                duracao_minutos=30,
            )

        # Mesmo horário, outro profissional, outra sala, mas mesmo equipamento
        sala2 = Sala.objects.create(nome='Consultório 02')
        with self.assertRaises(ValidationError):
            Agendamento.objects.create(
                paciente=self.paciente,
                profissional=self.admin,
                especialidade_motivo='Exame ECG',
                sala=sala2,
                equipamento=self.equip1,
                data_hora=horario + timedelta(minutes=5),
                duracao_minutos=30,
            )

    # 9. Geração e Disparo de Lembretes Automáticos
    def test_gerar_e_disparar_lembretes(self):
        self.client.login(username='recep_test', password='Password@1234')
        Agendamento.objects.create(
            paciente=self.paciente,
            profissional=self.medico,
            especialidade_motivo='Cardiologia',
            sala=self.sala1,
            data_hora=timezone.now() + timedelta(days=2),
            duracao_minutos=30,
            status='CONFIRMADO',
        )
        self.client.post(reverse('lembretes_gerar'))
        self.assertEqual(Lembrete.objects.count(), 1)
        lem = Lembrete.objects.first()
        self.assertEqual(lem.status, 'PENDENTE')

        self.client.post(reverse('lembrete_disparar', args=[lem.pk]))
        lem.refresh_from_db()
        self.assertEqual(lem.status, 'ENVIADO')
        self.assertIsNotNone(lem.enviado_em)

    # 10. CRUD de Catálogo (Tag, Doença, Medicamento) e Financeiro
    def test_crud_catalogo_e_financeiro(self):
        self.client.login(username='admin_test', password='Password@1234')
        self.client.post(reverse('tag_nova'), {'nome': 'Idoso', 'cor': 'blue'})
        self.assertTrue(Tag.objects.filter(nome='Idoso').exists())

        self.client.post(
            reverse('doenca_nova'),
            {'nome': 'Asma Brônquica', 'cid_10': 'J45', 'gravidade': 'CRONICA'},
        )
        self.assertTrue(Doenca.objects.filter(nome='Asma Brônquica').exists())

        self.client.post(
            reverse('medicamento_novo'),
            {
                'nome': 'Salbutamol',
                'principio_ativo': 'Sulfato de Salbutamol',
                'dosagem': '100mcg',
                'forma_farmaceutica': 'SPRAY',
            },
        )
        self.assertTrue(Medicamento.objects.filter(nome='Salbutamol').exists())

        self.client.post(
            reverse('financeiro_novo'),
            {
                'paciente': self.paciente.pk,
                'descricao': 'Consulta Particular',
                'tipo': 'RECEITA',
                'valor': '250.00',
                'forma_pagamento': 'PIX',
                'status': 'PAGO',
                'data_vencimento': date.today().isoformat(),
            },
        )
        self.assertEqual(LancamentoFinanceiro.objects.filter(status='PAGO').count(), 1)

    # 11. Endpoints AJAX para busca e criação rápida de condições, tags e medicamentos
    def test_ajax_busca_e_criacao_catalogo(self):
        self.client.login(username='medico_test', password='Password@1234')

        resp = self.client.get(reverse('api_catalogo_buscar', args=['doencas']) + '?q=Hipert')
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(len(data['results']), 1)
        self.assertIn('Hipertensão', data['results'][0]['label'])

        resp_create = self.client.post(
            reverse('api_catalogo_criar', args=['doencas']),
            {'nome': 'Enxaqueca Crônica'},
        )
        self.assertEqual(resp_create.status_code, 201)
        self.assertTrue(Doenca.objects.filter(nome='Enxaqueca Crônica').exists())

        resp_med = self.client.post(
            reverse('api_catalogo_criar', args=['medicamentos']),
            {'nome': 'Dipirona 500mg'},
        )
        self.assertEqual(resp_med.status_code, 201)
        self.assertTrue(Medicamento.objects.filter(nome='Dipirona 500mg').exists())

    # 12. Manual do Usuário publicado no servidor (/manual/ e /manual/pdf/)
    def test_manual_usuario_acessivel_em_html_e_pdf(self):
        resp_html = self.client.get(reverse('manual_usuario'))
        self.assertEqual(resp_html.status_code, 200)
        self.assertContains(resp_html, 'Manual do Usuário')

        resp_pdf = self.client.get(reverse('manual_usuario_pdf'))
        self.assertEqual(resp_pdf.status_code, 200)
        self.assertEqual(resp_pdf['Content-Type'], 'application/pdf')
        resp_pdf.close()


class MedFlowFixturesTest(TestCase):
    fixtures = ['catalogo_inicial.json', 'dados_demonstracao.json']

    def test_fixtures_carregam_corretamente(self):
        self.assertGreaterEqual(Tag.objects.count(), 4)
        self.assertGreaterEqual(Doenca.objects.count(), 4)
        self.assertGreaterEqual(Medicamento.objects.count(), 3)
        self.assertGreaterEqual(Sala.objects.count(), 3)
        self.assertGreaterEqual(Equipamento.objects.count(), 2)
        self.assertGreaterEqual(User.objects.count(), 4)
        self.assertGreaterEqual(Paciente.objects.count(), 4)
        self.assertGreaterEqual(Agendamento.objects.count(), 3)
        self.assertGreaterEqual(RegistroProntuario.objects.count(), 1)
        self.assertGreaterEqual(Lembrete.objects.count(), 3)
        self.assertGreaterEqual(LancamentoFinanceiro.objects.count(), 2)


class MedFlowAnexosTest(TestCase):
    PDF_VALIDO = b'%PDF-1.4\n1 0 obj\n<<>>\nendobj\n%%EOF\n'
    PNG_VALIDO = (
        b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01'
        b'\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc`\x00\x00'
        b'\x00\x02\x00\x01\xe2!\xbc3\x00\x00\x00\x00IEND\xaeB`\x82'
    )

    def setUp(self):
        self.admin = User.objects.create_user(
            username='admin_anexo',
            password='Password@1234',
            first_name='Admin',
            is_staff=True,
            is_superuser=True,
        )
        PerfilUsuario.objects.create(user=self.admin, cargo='ADMIN')

        self.medico = User.objects.create_user(
            username='medico_anexo',
            password='Password@1234',
            first_name='Dra. Clara',
        )
        PerfilUsuario.objects.create(user=self.medico, cargo='MEDICO')

        self.recepcao = User.objects.create_user(
            username='recep_anexo',
            password='Password@1234',
            first_name='Pedro',
        )
        PerfilUsuario.objects.create(user=self.recepcao, cargo='RECEPCIONISTA')

        self.paciente = Paciente.objects.create(
            nome_completo='Paciente Anexos',
            cpf='52998224725',
            data_nascimento=date(1990, 3, 10),
            telefone='(84) 99999-2222',
        )

    def test_upload_visualizacao_e_exclusao_anexo_paciente(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            with override_settings(MEDIA_ROOT=tmpdir):
                self.client.login(username='medico_anexo', password='Password@1234')

                # Upload PDF válido
                pdf_file = SimpleUploadedFile('exame.pdf', self.PDF_VALIDO, content_type='application/pdf')
                resp = self.client.post(
                    reverse('paciente_anexo_criar', args=[self.paciente.pk]),
                    {'titulo': 'Exame Sangue', 'categoria': 'EXAME', 'arquivo': pdf_file},
                )
                self.assertEqual(resp.status_code, 302)
                self.assertEqual(AnexoPaciente.objects.count(), 1)

                # Upload PNG válido
                png_file = SimpleUploadedFile('lesao.png', self.PNG_VALIDO, content_type='image/png')
                self.client.post(
                    reverse('paciente_anexo_criar', args=[self.paciente.pk]),
                    {'titulo': 'Foto Clínica', 'categoria': 'IMAGEM_CLINICA', 'arquivo': png_file},
                )
                self.assertEqual(AnexoPaciente.objects.count(), 2)

                # Rejeita arquivo malicioso ou disfarçado
                fake_pdf = SimpleUploadedFile('malicioso.pdf', b'<html>alert(1)</html>', content_type='application/pdf')
                self.client.post(
                    reverse('paciente_anexo_criar', args=[self.paciente.pk]),
                    {'titulo': 'Falso PDF', 'categoria': 'EXAME', 'arquivo': fake_pdf},
                )
                self.assertEqual(AnexoPaciente.objects.count(), 2)

                anexo = AnexoPaciente.objects.first()

                # Usuário autenticado consegue abrir o arquivo
                resp_file = self.client.get(reverse('paciente_anexo_arquivo', args=[anexo.pk]))
                self.assertEqual(resp_file.status_code, 200)
                resp_file.close()

                # Exclusão funciona e limpa o banco
                resp_del = self.client.post(reverse('paciente_anexo_excluir', args=[anexo.pk]))
                self.assertEqual(resp_del.status_code, 302)
                self.assertEqual(AnexoPaciente.objects.count(), 1)

                # Usuário anônimo é redirecionado para login ao tentar baixar
                restante = AnexoPaciente.objects.first()
                self.client.logout()
                resp_anon = self.client.get(reverse('paciente_anexo_arquivo', args=[restante.pk]))
                self.assertEqual(resp_anon.status_code, 302)
                self.assertIn('/entrar/', resp_anon.url)

    def test_upload_e_autorizacao_anexo_perfil_usuario(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            with override_settings(MEDIA_ROOT=tmpdir):
                self.client.login(username='medico_anexo', password='Password@1234')

                # Usuário pode adicionar imagem e PDF ao próprio perfil
                img = SimpleUploadedFile('avatar.png', self.PNG_VALIDO, content_type='image/png')
                resp = self.client.post(
                    reverse('usuario_anexo_criar', args=[self.medico.pk]),
                    {'titulo': 'Foto Oficial', 'categoria': 'FOTO_PERFIL', 'arquivo': img},
                )
                self.assertEqual(resp.status_code, 302)
                self.assertEqual(AnexoUsuario.objects.count(), 1)

                anexo = AnexoUsuario.objects.first()

                # Outro usuário não-admin não pode visualizar nem excluir o arquivo do médico
                self.client.login(username='recep_anexo', password='Password@1234')
                resp_negado = self.client.get(reverse('usuario_anexo_arquivo', args=[anexo.pk]))
                self.assertEqual(resp_negado.status_code, 302)
                self.assertEqual(resp_negado.url, reverse('painel'))

                resp_del_negado = self.client.post(reverse('usuario_anexo_excluir', args=[anexo.pk]))
                self.assertEqual(resp_del_negado.status_code, 302)
                self.assertEqual(AnexoUsuario.objects.count(), 1)

                # Admin pode visualizar e excluir
                self.client.login(username='admin_anexo', password='Password@1234')
                resp_admin = self.client.get(reverse('usuario_anexo_arquivo', args=[anexo.pk]))
                self.assertEqual(resp_admin.status_code, 200)
                resp_admin.close()

                resp_admin_del = self.client.post(reverse('usuario_anexo_excluir', args=[anexo.pk]))
                self.assertEqual(resp_admin_del.status_code, 302)
                self.assertEqual(AnexoUsuario.objects.count(), 0)


class MedFlowFinanceiroStatsTest(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username='admin_fin',
            password='Password@1234',
            first_name='Gestor',
            last_name='Financeiro',
            is_staff=True,
            is_superuser=True,
        )
        PerfilUsuario.objects.create(user=self.admin, cargo='ADMIN')

        self.medico = User.objects.create_user(
            username='dra_cardio',
            password='Password@1234',
            first_name='Dra. Beatriz',
            last_name='Alves',
        )
        PerfilUsuario.objects.create(
            user=self.medico, cargo='MEDICO', especialidade='Cardiologia'
        )

        self.paciente_part = Paciente.objects.create(
            nome_completo='Lucas Particular',
            cpf='52998224725',
            data_nascimento=date(1990, 6, 15),
            telefone='(84) 99999-3333',
            convenio='Particular',
        )
        self.paciente_conv = Paciente.objects.create(
            nome_completo='Carla Convenio',
            cpf='11144477735',
            data_nascimento=date(1982, 3, 20),
            telefone='(84) 99999-4444',
            convenio='Unimed',
        )
        self.ag = Agendamento.objects.create(
            paciente=self.paciente_part,
            profissional=self.medico,
            especialidade_motivo='Cardiologia',
            data_hora=timezone.now() - timedelta(days=2),
            duracao_minutos=30,
            status='CONCLUIDO',
            valor=Decimal('300.00'),
        )

    def test_financeiro_vazio_renderiza_sem_erros(self):
        self.client.login(username='admin_fin', password='Password@1234')
        resp = self.client.get(reverse('financeiro_lista'))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.context['saldo'], Decimal('0.00'))
        self.assertEqual(resp.context['margem_liquida'], Decimal('0.0'))
        self.assertEqual(resp.context['ticket_medio'], Decimal('0.00'))

    def test_indicadores_dre_inadimplencia_graficos_e_filtros(self):
        hoje = timezone.localdate()
        # Receita paga vinculada a consulta (no dia)
        l_pago = LancamentoFinanceiro.objects.create(
            agendamento=self.ag,
            paciente=self.paciente_part,
            descricao='Consulta Cardiologia',
            tipo='RECEITA',
            categoria='CONSULTA',
            valor=Decimal('300.00'),
            forma_pagamento='PIX',
            status='PAGO',
            data_vencimento=hoje - timedelta(days=2),
            data_pagamento=hoje - timedelta(days=1),
            registrado_por=self.admin,
        )
        # Receita pendente vencida há 10 dias (inadimplência)
        LancamentoFinanceiro.objects.create(
            paciente=self.paciente_conv,
            descricao='Repasse Unimed Atrasado',
            tipo='RECEITA',
            categoria='CONVENIO_REPASSE',
            valor=Decimal('200.00'),
            forma_pagamento='CONVENIO',
            status='PENDENTE',
            data_vencimento=hoje - timedelta(days=10),
            registrado_por=self.admin,
        )
        # Receita pendente a vencer em 5 dias
        LancamentoFinanceiro.objects.create(
            paciente=self.paciente_part,
            descricao='Exame ECG Futuro',
            tipo='RECEITA',
            categoria='EXAME_PROCEDIMENTO',
            valor=Decimal('100.00'),
            forma_pagamento='CARTAO_CREDITO',
            status='PENDENTE',
            data_vencimento=hoje + timedelta(days=5),
            registrado_por=self.admin,
        )
        # Receita cancelada
        LancamentoFinanceiro.objects.create(
            paciente=self.paciente_part,
            descricao='Consulta Cancelada',
            tipo='RECEITA',
            categoria='CONSULTA',
            valor=Decimal('150.00'),
            forma_pagamento='PIX',
            status='CANCELADO',
            data_vencimento=hoje - timedelta(days=1),
            registrado_por=self.admin,
        )
        # Despesa paga
        LancamentoFinanceiro.objects.create(
            descricao='Aluguel Clínica',
            tipo='DESPESA',
            categoria='INFRAESTRUTURA',
            valor=Decimal('150.00'),
            forma_pagamento='TRANSFERENCIA',
            status='PAGO',
            data_vencimento=hoje - timedelta(days=3),
            data_pagamento=hoje - timedelta(days=3),
            registrado_por=self.admin,
        )
        # Despesa pendente a vencer
        LancamentoFinanceiro.objects.create(
            descricao='Software Clínico',
            tipo='DESPESA',
            categoria='ADMINISTRATIVO',
            valor=Decimal('50.00'),
            forma_pagamento='TRANSFERENCIA',
            status='PENDENTE',
            data_vencimento=hoje + timedelta(days=4),
            registrado_por=self.admin,
        )

        self.client.login(username='admin_fin', password='Password@1234')
        resp = self.client.get(reverse('financeiro_lista'))
        self.assertEqual(resp.status_code, 200)
        ctx = resp.context

        # KPIs principais e DRE
        self.assertEqual(ctx['receitas_pagas'], Decimal('300.00'))
        self.assertEqual(ctx['receitas_pendentes'], Decimal('300.00'))
        self.assertEqual(ctx['receitas_canceladas'], Decimal('150.00'))
        self.assertEqual(ctx['despesas_pagas'], Decimal('150.00'))
        self.assertEqual(ctx['despesas_pendentes'], Decimal('50.00'))
        self.assertEqual(ctx['saldo'], Decimal('150.00'))
        self.assertEqual(ctx['saldo_projetado'], Decimal('400.00'))
        self.assertEqual(ctx['margem_liquida'], Decimal('50.0'))
        self.assertEqual(ctx['indice_despesas'], Decimal('50.0'))
        self.assertEqual(ctx['razao_cobertura'], Decimal('2.0'))
        self.assertEqual(ctx['ticket_medio'], Decimal('200.00'))
        self.assertEqual(ctx['taxa_recebimento'], Decimal('50.0'))
        self.assertEqual(ctx['receitas_atrasadas'], Decimal('200.00'))
        self.assertEqual(ctx['qtd_receitas_atrasadas'], 1)
        self.assertEqual(ctx['media_dias_atraso'], 10)
        self.assertEqual(ctx['taxa_cancelamento'], Decimal('20.0'))
        self.assertEqual(ctx['pmr_dias'], 1.0)

        # Coordenadas SVG devem usar ponto decimal (nunca vírgula pt-BR)
        for p in ctx['chart_mensal']['pontos']:
            self.assertNotIn(',', p['cx'])
            self.assertNotIn(',', p['rec_y'])
        self.assertNotIn(',', ctx['chart_mensal']['y_zero'])

        # Segmentações
        prof_nomes = [p['nome'] for p in ctx['faturamento_profissionais']['itens']]
        self.assertIn('Dra. Beatriz Alves', prof_nomes)
        conv_nomes = [c['nome'] for c in ctx['faturamento_convenios']['itens']]
        self.assertIn('Particular', conv_nomes)
        self.assertIn('Unimed', conv_nomes)

        # Filtro de contas em atraso
        resp_atraso = self.client.get(reverse('financeiro_lista') + '?status=ATRASADO')
        self.assertEqual(resp_atraso.status_code, 200)
        self.assertEqual(resp_atraso.context['lancamentos'].count(), 1)
        self.assertEqual(resp_atraso.context['lancamentos'].first().descricao, 'Repasse Unimed Atrasado')

        # Edição de lançamento
        resp_edit = self.client.post(
            reverse('financeiro_editar', args=[l_pago.pk]),
            {
                'paciente': self.paciente_part.pk,
                'descricao': 'Consulta Cardiologia Revisada',
                'tipo': 'RECEITA',
                'categoria': 'CONSULTA',
                'valor': '320.00',
                'forma_pagamento': 'PIX',
                'status': 'PAGO',
                'data_vencimento': (hoje - timedelta(days=2)).isoformat(),
                'observacoes': 'Recibo #99',
            },
        )
        self.assertEqual(resp_edit.status_code, 302)
        l_pago.refresh_from_db()
        self.assertEqual(l_pago.valor, Decimal('320.00'))
        self.assertEqual(l_pago.observacoes, 'Recibo #99')

        # Exportação CSV respeita filtros
        resp_csv = self.client.get(reverse('financeiro_exportar_csv') + '?tipo=DESPESA')
        self.assertEqual(resp_csv.status_code, 200)
        self.assertIn('text/csv', resp_csv['Content-Type'])
        csv_text = resp_csv.content.decode('utf-8-sig')
        self.assertIn('Aluguel Clínica', csv_text)
        self.assertNotIn('Consulta Cardiologia Revisada', csv_text)
        self.assertTrue(LogAuditoria.objects.filter(acao='EXPORTOU_FINANCEIRO_CSV').exists())




