# Documentação Técnica e Funcional — MedFlow

Bem-vindo à documentação do **MedFlow**, sistema *on-premise* de gestão clínica, operacional e financeira desenvolvido em **Python**, **Django 6.1** e **SQLite**, projetado para consultórios e clínicas de pequeno e médio porte com conformidade **LGPD** e operação 100% local (sem dependências de CDNs externos).

## Navegação da Documentação

- **[Protótipos e Capturas de Tela](prototipos/README.md)** — Galeria visual completa das 11 telas e abas do sistema.
- **[Diagramas de Arquitetura e Dados](diagramas/README.md)** — Arquitetura *on-premise*, diagrama ER do banco SQLite e fluxo operacional/financeiro.
- **[README Principal](../README.md)** — Guia rápido de instalação, execução local, contas de demonstração e testes.

---

## Módulos do Sistema

### 1. Painel de Atendimento (`/`)
- Consolida os indicadores diários: total de pacientes ativos, consultas do dia, consultas confirmadas e lembretes pendentes.
- Exibe a agenda do dia, os 5 pacientes cadastrados mais recentemente com suas tags/comorbidades e atalhos diretos para os módulos principais.

### 2. Gestão de Pacientes e Prontuário Eletrônico — PEP (`/pacientes/`)
- Validação matemática de CPF (`validators.py`), formatação padrão e **mascaramento automático LGPD** (`***.982.247-**`) nas listagens.
- Revelação do CPF completo sob demanda (`?ver_cpf=1`) com registro obrigatório em `LogAuditoria`.
- Edição rápida no perfil do paciente de descrição clínica, alergias, tags, doenças e medicamentos contínuos com seletores pesquisáveis via AJAX (`/api/catalogo/<tipo>/`) e criação instantânea sem recarregar a página.
- Prontuário Eletrônico com tipos (`ANAMNESE`, `EVOLUCAO`, `PRESCRICAO`, `EXAME`, `ATESTADO`), sincronização automática de diagnósticos na ficha do paciente e linha do tempo cronológica.
- Upload autenticado de **PDFs e imagens** (`AnexoPaciente`) com validação de assinatura mágica de arquivo (`validar_arquivo_pdf_ou_imagem`, limite de 10 MB) e visualização/download protegidos por sessão.

### 3. Cronograma de Agendamentos (`/agendamentos/`)
- Filtros temporais (`Hoje`, `Amanhã`, `Próximos 7 Dias`, `Futuras`, `Todas as Datas`), status e busca por paciente/profissional.
- **Bloqueio automático de duplo agendamento** no modelo (`Agendamento.clean()`) verificando sobreposição de horários para **profissional**, **sala** e **equipamento**.
- Criação automática de `LancamentoFinanceiro` pendente com classificação automática de categoria (`CONSULTA`, `FISIOTERAPIA` ou `EXAME_PROCEDIMENTO`) sempre que o agendamento possuir valor positivo.

### 4. Central de Lembretes Automáticos (`/lembretes/`)
- Geração em lote para consultas agendadas nos próximos 7 dias que ainda não possuem lembrete.
- Disparo individual registrado em auditoria nos canais **WhatsApp**, **SMS** e **E-mail**.

### 5. Catálogo Clínico (`/catalogo/`) e Recursos (`/recursos/`)
- CRUD completo de **Tags Clínicas**, **Doenças/Comorbidades (CID-10)** e **Medicamentos** (princípio ativo, dosagem, forma farmacêutica, contraindicações).
- Cadastro e controle de disponibilidade de **Salas** e **Equipamentos** da clínica.

### 6. Financeiro e Inteligência Gerencial (`/financeiro/`)
Motor analítico dedicado em `baseApp/financeiro_stats.py` e visualização responsiva em `templates/financeiro/lista.html`:

- **Filtros de Período:** `Todo o Período`, `Mês Atual`, `Últimos 30 Dias`, `Últimos 90 Dias`, `Este Ano` e intervalo personalizado (`De / Até`), recalculando todos os KPIs, gráficos e tabelas.
- **Indicadores Principais & Comparativo Temporal (MoM / PoP):**
  - Receitas Recebidas (Caixa), Despesas Pagas (% sobre receita), Saldo Líquido Realizado (`Receitas Pagas - Despesas Pagas`) com **Margem Líquida (%)**, e **Previsão de Caixa Projetado** (`Saldo + Receitas Pendentes - Despesas Pendentes`).
  - Variações percentuais em relação ao período anterior (com semântica invertida para despesas).
- **Indicadores de Eficiência e Risco:**
  - **Ticket Médio** (com faixa mínimo–máximo), **Taxa de Recebimento (Adimplência)**, **Inadimplência / Contas Vencidas** (valor, taxa e atraso médio em dias) e **Cancelamentos & Perdas**.
- **Gráficos SVG Nativos & DRE Gerencial:**
  - **Evolução do Fluxo de Caixa Mensal:** gráfico SVG responsivo com barras agrupadas (Receitas vs. Despesas), linha de saldo líquido, tooltips interativos (`static/js/medflow_financeiro.js`), médias mensais e melhor mês.
  - **DRE Gerencial Simplificado:** Receita Bruta → Cancelamentos → Receita Líquida (Recebida/Pendente) → Despesas Pagas/Provisionadas → Resultado Realizado e Projetado, acompanhado de **Margem Líquida**, **Cobertura Rec/Desp** e **PMR (Prazo Médio de Recebimento)**.
  - **Formas de Pagamento (Donut SVG):** distribuição por `PIX`, `Cartão de Crédito`, `Cartão de Débito`, `Dinheiro`, `Convênio` e `Transferência / Boleto`.
  - **Categorias Financeiras (Centro de Custos):** origens de receita vs. centros de despesa.
- **Inteligência Clínica & Controles:**
  - **Faturamento por Profissional / Especialidade** (vinculado às consultas + receitas avulsas).
  - **Particular vs. Convênios** e **Aging de Contas a Receber** (`+30d vencidas`, `1–30d vencidas`, `até 7d`, `+7d`).
  - **Extrato com filtros combinados** (incluindo `Em Atraso`), subtotais filtrados, edição (`/financeiro/<id>/editar/`), reabertura de cancelados e **exportação CSV** (`/financeiro/exportar-csv/`, UTF-8 BOM + delimitador `;`).

### 7. Usuários, RBAC e Segurança LGPD (`/usuarios/`)

| Cargo (`PerfilUsuario.cargo`) | Painel / Pacientes / Agenda / Financeiro | Prontuário Eletrônico (PEP) | Gestão de Usuários & Auditoria | Anexos de Perfil Próprio |
| :--- | :---: | :---: | :---: | :---: |
| `ADMIN` (Administrador / Gestor) | Sim | Sim | Sim | Todos os perfis |
| `MEDICO` (Médico) | Sim | Sim | Não | Próprio perfil |
| `FISIOTERAPEUTA` (Fisioterapeuta) | Sim | Sim | Não | Próprio perfil |
| `RECEPCIONISTA` (Recepcionista) | Sim | Não | Não | Próprio perfil |

**Controles de Segurança Ativos (`config/settings.py` e `baseApp/security.py`):**
- Autenticação obrigatória em todas as rotas de negócio (`@login_required`, `@prontuario_required`, `@admin_required`).
- Proteção CSRF em todos os formulários `POST`, `X_FRAME_OPTIONS = 'DENY'`, `SECURE_CONTENT_TYPE_NOSNIFF = True`, `SESSION_COOKIE_HTTPONLY = True`, `CSRF_COOKIE_HTTPONLY = True` e sessão de 8 horas (turno clínico).
- Trilha imutável de auditoria (`LogAuditoria`) com usuário, ação, detalhes, IP e timestamp.

---

## Estrutura de Diretórios

```text
clinicaProjeto/
├── config/                 # Settings, URLs raiz, WSGI/ASGI
├── baseApp/
│   ├── models.py           # 14 modelos clínicos, operacionais, financeiros e LGPD
│   ├── financeiro_stats.py # Motor de KPIs, DRE, aging e geometria SVG do financeiro
│   ├── views.py            # Views HTML, endpoints AJAX e exportação CSV
│   ├── forms.py            # Formulários com MaterialFormMixin e validações
│   ├── security.py         # RBAC decorators e registro de auditoria LGPD
│   ├── validators.py       # Validação/mascaramento de CPF e magic bytes PDF/imagem
│   ├── fixtures/           # catalogo_inicial.json e dados_demonstracao.json
│   ├── management/commands/# Comando popular_medflow
│   └── tests.py            # Suíte automatizada (17 testes)
├── templates/              # Templates HTML (Material UI próprio)
├── static/                 # CSS puro (medflow.css) e JS leve (AJAX + tooltips SVG)
└── docs/                   # Documentação, diagramas Mermaid e capturas de tela
```
