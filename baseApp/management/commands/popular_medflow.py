from datetime import date, timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.utils import timezone

from baseApp.models import (
    Agendamento,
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


class Command(BaseCommand):
    help = 'Popula o banco SQLite local do MedFlow com dados iniciais de demonstração.'

    def handle(self, *args, **options):
        # 1. Usuários e Perfis
        admin_user, created = User.objects.get_or_create(
            username='admin',
            defaults={
                'first_name': 'Gestor',
                'last_name': 'MedFlow',
                'email': 'admin@medflow.local',
                'is_staff': True,
                'is_superuser': True,
            },
        )
        if created:
            admin_user.set_password('MedFlow@2026')
            admin_user.save()
        PerfilUsuario.objects.get_or_create(
            user=admin_user,
            defaults={'cargo': 'ADMIN', 'especialidade': 'Gestão Clínica'},
        )

        dra_juliana, created = User.objects.get_or_create(
            username='dra.juliana',
            defaults={
                'first_name': 'Dra. Juliana',
                'last_name': 'Costa',
                'email': 'juliana.costa@medflow.local',
            },
        )
        if created:
            dra_juliana.set_password('MedFlow@2026')
            dra_juliana.save()
        PerfilUsuario.objects.get_or_create(
            user=dra_juliana,
            defaults={
                'cargo': 'MEDICO',
                'especialidade': 'Cardiologia',
                'registro_conselho': 'CRM/RN 4512',
                'telefone': '(84) 99100-1001',
            },
        )

        dr_renato, created = User.objects.get_or_create(
            username='dr.renato',
            defaults={
                'first_name': 'Dr. Renato',
                'last_name': 'Silva',
                'email': 'renato.silva@medflow.local',
            },
        )
        if created:
            dr_renato.set_password('MedFlow@2026')
            dr_renato.save()
        PerfilUsuario.objects.get_or_create(
            user=dr_renato,
            defaults={
                'cargo': 'MEDICO',
                'especialidade': 'Endocrinologia',
                'registro_conselho': 'CRM/RN 5820',
                'telefone': '(84) 99100-1002',
            },
        )

        recepcao, created = User.objects.get_or_create(
            username='recepcao',
            defaults={
                'first_name': 'Camila',
                'last_name': 'Recepção',
                'email': 'recepcao@medflow.local',
            },
        )
        if created:
            recepcao.set_password('MedFlow@2026')
            recepcao.save()
        PerfilUsuario.objects.get_or_create(
            user=recepcao,
            defaults={'cargo': 'RECEPCIONISTA', 'telefone': '(84) 99100-1003'},
        )

        # 2. Tags Clínicas
        tag_hipertenso, _ = Tag.objects.get_or_create(
            nome='Hipertenso',
            defaults={'cor': 'amber', 'descricao': 'Paciente com acompanhamento de pressão arterial.'},
        )
        tag_diabetico, _ = Tag.objects.get_or_create(
            nome='Diabético',
            defaults={'cor': 'red', 'descricao': 'Controle glicêmico periódico.'},
        )
        tag_alergico, _ = Tag.objects.get_or_create(
            nome='Alérgico',
            defaults={'cor': 'purple', 'descricao': 'Atenção redobrada antes de prescrições.'},
        )
        tag_prioritario, _ = Tag.objects.get_or_create(
            nome='Prioritário',
            defaults={'cor': 'teal', 'descricao': 'Atendimento prioritário conforme legislação.'},
        )

        # 3. Doenças / Comorbidades
        d_has, _ = Doenca.objects.get_or_create(
            nome='Hipertensão Arterial Sistêmica',
            defaults={'cid_10': 'I10', 'gravidade': 'CRONICA'},
        )
        d_dm2, _ = Doenca.objects.get_or_create(
            nome='Diabetes Mellitus Tipo 2',
            defaults={'cid_10': 'E11', 'gravidade': 'CRONICA'},
        )
        d_rinite, _ = Doenca.objects.get_or_create(
            nome='Rinite Alérgica Crônica',
            defaults={'cid_10': 'J30', 'gravidade': 'MODERADA'},
        )
        d_tendinite, _ = Doenca.objects.get_or_create(
            nome='Tendinite Patelar Bilateral',
            defaults={'cid_10': 'M76.5', 'gravidade': 'MODERADA'},
        )

        # 4. Medicamentos
        m_losartana, _ = Medicamento.objects.get_or_create(
            nome='Losartana Potássica',
            defaults={
                'principio_ativo': 'Losartana',
                'dosagem': '50mg',
                'forma_farmaceutica': 'COMPRIMIDO',
                'descricao': 'Anti-hipertensivo para controle de pressão arterial.',
            },
        )
        m_metformina, _ = Medicamento.objects.get_or_create(
            nome='Cloridrato de Metformina',
            defaults={
                'principio_ativo': 'Metformina',
                'dosagem': '850mg',
                'forma_farmaceutica': 'COMPRIMIDO',
                'descricao': 'Antidiabético oral de primeira linha.',
            },
        )
        m_loratadina, _ = Medicamento.objects.get_or_create(
            nome='Loratadina',
            defaults={
                'principio_ativo': 'Loratadina',
                'dosagem': '10mg',
                'forma_farmaceutica': 'COMPRIMIDO',
                'descricao': 'Anti-histamínico para rinite alérgica.',
            },
        )

        # 5. Salas e Equipamentos
        sala_01, _ = Sala.objects.get_or_create(
            nome='Consultório 01',
            defaults={'tipo': 'CONSULTORIO', 'localizacao': 'Térreo - Ala A'},
        )
        sala_02, _ = Sala.objects.get_or_create(
            nome='Consultório 02',
            defaults={'tipo': 'CONSULTORIO', 'localizacao': 'Térreo - Ala B'},
        )
        sala_fisio, _ = Sala.objects.get_or_create(
            nome='Sala de Fisioterapia',
            defaults={'tipo': 'FISIOTERAPIA', 'localizacao': '1º Andar'},
        )
        eq_ecg, _ = Equipamento.objects.get_or_create(
            nome='Eletrocardiógrafo Digital',
            defaults={'codigo_patrimonio': 'MF-ECG-01', 'sala_padrao': sala_01},
        )
        eq_mapa, _ = Equipamento.objects.get_or_create(
            nome='Monitor MAPA 24h',
            defaults={'codigo_patrimonio': 'MF-MAPA-02', 'sala_padrao': sala_02},
        )

        # 6. Pacientes (com CPFs válidos)
        p_ana, _ = Paciente.objects.get_or_create(
            cpf='529.982.247-25',
            defaults={
                'nome_completo': 'Ana Beatriz Ferreira',
                'data_nascimento': date(1988, 4, 15),
                'telefone': '(84) 98765-4321',
                'email': 'ana.ferreira@exemplo.com',
                'convenio': 'Particular',
                'tipo_sanguineo': 'O+',
                'descricao': 'Paciente executiva corporativa, realiza acompanhamento cardiológico regular e controle pressórico.',
            },
        )
        p_ana.tags.add(tag_hipertenso)
        p_ana.doencas.add(d_has)
        p_ana.medicamentos_continuos.add(m_losartana)

        p_carlos, _ = Paciente.objects.get_or_create(
            cpf='111.444.777-35',
            defaults={
                'nome_completo': 'Carlos Eduardo Rocha',
                'data_nascimento': date(1962, 10, 5),
                'telefone': '(84) 99876-5432',
                'email': 'carlos.rocha@exemplo.com',
                'convenio': 'Unimed',
                'tipo_sanguineo': 'A+',
                'descricao': 'Aposentado, acompanhamento semestral de glicemia e avaliação endocrinológica.',
            },
        )
        p_carlos.tags.add(tag_diabetico, tag_prioritario)
        p_carlos.doencas.add(d_dm2)
        p_carlos.medicamentos_continuos.add(m_metformina)

        p_mariana, _ = Paciente.objects.get_or_create(
            cpf='390.533.447-05',
            defaults={
                'nome_completo': 'Mariana Santos Albuquerque',
                'data_nascimento': date(1997, 8, 9),
                'telefone': '(84) 97654-3210',
                'email': 'mariana.santos@exemplo.com',
                'convenio': 'Particular',
                'tipo_sanguineo': 'B+',
                'alergias': 'Dipirona e poeira doméstica',
                'descricao': 'Estudante universitária de arquitetura, crises sazonais de rinite alérgica.',
            },
        )
        p_mariana.tags.add(tag_alergico)
        p_mariana.doencas.add(d_rinite)
        p_mariana.medicamentos_continuos.add(m_loratadina)

        p_rodrigo, _ = Paciente.objects.get_or_create(
            cpf='714.287.938-60',
            defaults={
                'nome_completo': 'Rodrigo Mendes de Oliveira',
                'data_nascimento': date(1993, 2, 12),
                'telefone': '(84) 96123-4567',
                'email': 'rodrigo.mendes@exemplo.com',
                'convenio': 'Particular',
                'tipo_sanguineo': 'AB+',
                'descricao': 'Praticante regular de corrida de rua em reabilitação fisioterapêutica.',
            },
        )
        p_rodrigo.doencas.add(d_tendinite)

        # 7. Agendamentos de Hoje e Amanhã
        hoje_base = timezone.localtime().replace(hour=14, minute=30, second=0, microsecond=0)
        if not Agendamento.objects.exists():
            ag1 = Agendamento.objects.create(
                paciente=p_carlos,
                profissional=dr_renato,
                especialidade_motivo='Endocrinologia — Acompanhamento Glicêmico',
                sala=sala_01,
                equipamento=eq_ecg,
                data_hora=hoje_base,
                duracao_minutos=30,
                status='CONFIRMADO',
                observacoes_queixas='Trazer exames laboratoriais recentes (HbA1c).',
                valor=Decimal('220.00'),
                criado_por=recepcao,
            )
            ag2 = Agendamento.objects.create(
                paciente=p_ana,
                profissional=dra_juliana,
                especialidade_motivo='Cardiologia — Avaliação de Monitoramento Pressórico',
                sala=sala_02,
                equipamento=eq_mapa,
                data_hora=hoje_base.replace(hour=16, minute=0),
                duracao_minutos=30,
                status='CONFIRMADO',
                observacoes_queixas='Paciente trouxe mapa de pressão arterial semanal.',
                valor=Decimal('200.00'),
                criado_por=recepcao,
            )
            ag3 = Agendamento.objects.create(
                paciente=p_mariana,
                profissional=dra_juliana,
                especialidade_motivo='Clínica Geral — Crise Alérgica',
                sala=sala_02,
                data_hora=hoje_base + timedelta(days=1, hours=-3),
                duracao_minutos=30,
                status='AGENDADO',
                observacoes_queixas='Congestão nasal persistente há 5 dias.',
                valor=Decimal('180.00'),
                criado_por=recepcao,
            )

            # Lembretes
            Lembrete.objects.create(
                agendamento=ag2,
                canal='WHATSAPP',
                programado_para=ag2.data_hora - timedelta(hours=2),
                enviado_em=timezone.now(),
                status='ENVIADO',
                mensagem=f'Olá {p_ana.nome_completo}, confirmamos sua consulta com Dra. Juliana Costa na sala Consultório 02.',
            )
            Lembrete.objects.create(
                agendamento=ag1,
                canal='SMS',
                programado_para=ag1.data_hora - timedelta(hours=2),
                status='PENDENTE',
                mensagem=f'Lembrete MedFlow: Sua consulta presencial com Dr. Renato Silva está agendada para hoje às 14:30.',
            )
            Lembrete.objects.create(
                agendamento=ag3,
                canal='WHATSAPP',
                programado_para=ag3.data_hora - timedelta(hours=2),
                status='PENDENTE',
                mensagem=f'Olá {p_mariana.nome_completo}, sua consulta com Dra. Juliana Costa será amanhã.',
            )

            # Prontuário Eletrônico (PEP)
            reg = RegistroProntuario.objects.create(
                paciente=p_ana,
                agendamento=ag2,
                profissional=dra_juliana,
                tipo='ANAMNESE',
                queixa_principal='Acompanhamento de Hipertensão Arterial Sistêmica',
                anamnese_descricao='Paciente em bom estado geral, PA controlada em 125x80 mmHg com uso regular de Losartana.',
                posologia_prescricao='Losartana Potássica 50mg — 1 comprimido via oral pela manhã.',
                conduta_observacoes='Manter atividade física moderada e retorno em 90 dias.',
            )
            reg.doencas_diagnosticadas.add(d_has)
            reg.medicamentos_prescritos.add(m_losartana)

            # Financeiro (histórico realista multi-mês para gráficos e indicadores)
            hoje = date.today()
            LancamentoFinanceiro.objects.create(
                agendamento=ag1,
                paciente=p_carlos,
                descricao='Consulta Endocrinologia - Carlos Eduardo Rocha',
                tipo='RECEITA',
                categoria='CONSULTA',
                valor=Decimal('220.00'),
                forma_pagamento='PIX',
                status='PAGO',
                data_vencimento=hoje,
                data_pagamento=hoje,
                registrado_por=recepcao,
            )
            LancamentoFinanceiro.objects.create(
                agendamento=ag2,
                paciente=p_ana,
                descricao='Consulta Cardiologia - Ana Beatriz Ferreira',
                tipo='RECEITA',
                categoria='CONSULTA',
                valor=Decimal('200.00'),
                forma_pagamento='CARTAO_CREDITO',
                status='PENDENTE',
                data_vencimento=hoje - timedelta(days=5),
                registrado_por=recepcao,
            )
            LancamentoFinanceiro.objects.create(
                agendamento=ag3,
                paciente=p_mariana,
                descricao='Consulta Clínica Geral - Mariana Santos Albuquerque',
                tipo='RECEITA',
                categoria='CONSULTA',
                valor=Decimal('180.00'),
                forma_pagamento='CARTAO_DEBITO',
                status='PENDENTE',
                data_vencimento=hoje + timedelta(days=1),
                registrado_por=recepcao,
            )
            extras_fin = [
                (p_rodrigo, 'Pacote Fisioterapia Ortopédica', 'RECEITA', 'FISIOTERAPIA', Decimal('780.00'), 'PIX', 'PAGO', hoje - timedelta(days=95), hoje - timedelta(days=95)),
                (p_carlos, 'Repasse Convênio Unimed (Mês -3)', 'RECEITA', 'CONVENIO_REPASSE', Decimal('1650.00'), 'CONVENIO', 'PAGO', hoje - timedelta(days=90), hoje - timedelta(days=88)),
                (None, 'Aluguel e Condomínio (Mês -3)', 'DESPESA', 'INFRAESTRUTURA', Decimal('1220.00'), 'TRANSFERENCIA', 'PAGO', hoje - timedelta(days=92), hoje - timedelta(days=92)),
                (p_ana, 'Check-up Cardiológico + ECG', 'RECEITA', 'EXAME_PROCEDIMENTO', Decimal('1980.00'), 'CARTAO_CREDITO', 'PAGO', hoje - timedelta(days=62), hoje - timedelta(days=61)),
                (None, 'Aluguel e Insumos Clínicos (Mês -2)', 'DESPESA', 'INSUMOS', Decimal('1480.00'), 'TRANSFERENCIA', 'PAGO', hoje - timedelta(days=60), hoje - timedelta(days=60)),
                (p_carlos, 'Repasse Convênio Unimed (Mês -1)', 'RECEITA', 'CONVENIO_REPASSE', Decimal('2450.00'), 'CONVENIO', 'PAGO', hoje - timedelta(days=31), hoje - timedelta(days=29)),
                (None, 'Folha e Infraestrutura (Mês -1)', 'DESPESA', 'PESSOAL', Decimal('1620.00'), 'TRANSFERENCIA', 'PAGO', hoje - timedelta(days=30), hoje - timedelta(days=30)),
                (p_ana, 'Consultas Particulares Consolidado', 'RECEITA', 'CONSULTA', Decimal('2150.00'), 'PIX', 'PAGO', hoje - timedelta(days=3), hoje - timedelta(days=3)),
                (None, 'Aluguel da Clínica (Mês Atual)', 'DESPESA', 'INFRAESTRUTURA', Decimal('1260.00'), 'TRANSFERENCIA', 'PAGO', hoje - timedelta(days=2), hoje - timedelta(days=2)),
                (None, 'Contabilidade e Impostos (Provisionado)', 'DESPESA', 'ADMINISTRATIVO', Decimal('460.00'), 'TRANSFERENCIA', 'PENDENTE', hoje + timedelta(days=8), None),
            ]
            for pac, desc, tipo, cat, val, forma, st, dv, dp in extras_fin:
                LancamentoFinanceiro.objects.create(
                    paciente=pac,
                    descricao=desc,
                    tipo=tipo,
                    categoria=cat,
                    valor=val,
                    forma_pagamento=forma,
                    status=st,
                    data_vencimento=dv,
                    data_pagamento=dp,
                    registrado_por=admin_user,
                )

        self.stdout.write(self.style.SUCCESS('Dados iniciais do MedFlow populados com sucesso!'))
