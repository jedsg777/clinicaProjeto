# Protótipos e Capturas de Tela — MedFlow

Galeria visual de todas as abas e telas principais do sistema **MedFlow** em execução com o conjunto de dados de demonstração (`catalogo_inicial.json` + `dados_demonstracao.json`).

## Índice de Telas

| # | Tela / Aba | Rota | Descrição |
| :-: | :--- | :--- | :--- |
| 01 | [Autenticação (Login)](#01-autenticação-login) | `/entrar/` | Acesso protegido com autenticação obrigatória e proteção CSRF |
| 02 | [Painel de Atendimento](#02-painel-de-atendimento) | `/` | Indicadores do dia, agenda diária, pacientes recentes e atalhos |
| 03 | [Gestão de Pacientes](#03-gestão-de-pacientes) | `/pacientes/` | Listagem com mascaramento LGPD de CPF, busca e filtros clínicos |
| 04 | [Perfil do Paciente & Prontuário (PEP)](#04-perfil-do-paciente--prontuário-pep) | `/pacientes/<id>/` | Ficha clínica editável, seletores AJAX, linha do tempo PEP e anexos |
| 05 | [Cronograma de Agendamentos](#05-cronograma-de-agendamentos) | `/agendamentos/` | Agenda temporal com bloqueio de conflitos e mudança rápida de status |
| 06 | [Central de Lembretes](#06-central-de-lembretes) | `/lembretes/` | Geração em lote e disparo multicanal (WhatsApp, SMS e E-mail) |
| 07 | [Catálogo Clínico](#07-catálogo-clínico) | `/catalogo/` | Gestão de Tags, Doenças/Comorbidades (CID-10) e Medicamentos |
| 08 | [Salas e Equipamentos](#08-salas-e-equipamentos) | `/recursos/` | Controle de consultórios, salas e patrimônio clínico |
| 09 | [Financeiro (Faturamento e Inteligência)](#09-financeiro-faturamento-e-inteligência) | `/financeiro/` | Fluxo de caixa, DRE gerencial, gráficos SVG, aging e exportação CSV |
| 10 | [Usuários e Auditoria LGPD](#10-usuários-e-auditoria-lgpd) | `/usuarios/` | Controle de acesso por cargo (RBAC) e trilha de auditoria |
| 11 | [Perfil do Usuário e Arquivos](#11-perfil-do-usuário-e-arquivos) | `/usuarios/<id>/perfil/` | Dados do profissional e upload autenticado de PDFs e imagens |

---

## 01. Autenticação (Login)

Tela inicial de autenticação local *on-premise* com validação de credenciais, cookies `HttpOnly` e proteção CSRF.

![Tela de Login do MedFlow](imagens/01_login.png)

---

## 02. Painel de Atendimento

Visão executiva imediata com 4 KPIs operacionais (pacientes cadastrados, consultas hoje, confirmadas hoje e lembretes pendentes), cronograma do dia, pacientes recentes com tags/comorbidades e atalhos rápidos.

![Painel de Atendimento](imagens/02_painel.png)

---

## 03. Gestão de Pacientes

Listagem pesquisável por nome, CPF, e-mail, telefone, tag ou doença, exibindo **CPF mascarado (LGPD)**, idade, tags coloridas, comorbidades e quantidade de consultas.

![Gestão de Pacientes](imagens/03_pacientes.png)

---

## 04. Perfil do Paciente & Prontuário (PEP)

Ficha completa do paciente com revelação auditada do CPF, adição rápida de tags, seletores pesquisáveis via AJAX para tags/doenças/medicamentos, formulário de novo registro no Prontuário Eletrônico (restrito a profissionais e administradores), histórico de consultas, linha do tempo clínica e galeria de anexos (PDFs e imagens).

![Perfil do Paciente e Prontuário Eletrônico](imagens/04_paciente_detalhe.png)

---

## 05. Cronograma de Agendamentos

Acompanhamento de consultas por período (`Hoje`, `Amanhã`, `Próximos 7 Dias`, `Futuras`, `Todas as Datas`), filtros por status e busca, alocação de sala/equipamento com validação anti-conflito e transições rápidas de status (`Confirmar`, `Iniciar`, `Concluir`).

![Cronograma de Agendamentos](imagens/05_cronograma.png)

---

## 06. Central de Lembretes

Painel de notificações preventivas com geração automática em lote para os próximos 7 dias, filtros por canal/status e disparo individual via WhatsApp, SMS ou E-mail.

![Central de Lembretes Automáticos](imagens/06_lembretes.png)

---

## 07. Catálogo Clínico

Base estruturada em abas para manutenção de **Tags Clínicas** (com marcadores coloridos), **Doenças / Comorbidades** (com CID-10 e gravidade) e **Medicamentos** (princípio ativo, dosagem, forma farmacêutica e contraindicações).

![Catálogo Clínico](imagens/07_catalogo.png)

---

## 08. Salas e Equipamentos

Gestão de salas de atendimento e equipamentos médicos vinculados às salas padrão, integrados à verificação automática de conflitos de agenda.

![Salas e Equipamentos](imagens/08_salas_equipamentos.png)

---

## 09. Financeiro (Faturamento e Inteligência)

Painel gerencial completo 100% *on-premise* (gráficos SVG nativos, sem CDNs externos), contemplando:

- **Controle de período global** (`Todo o Período`, `Mês Atual`, `Últimos 30 Dias`, `Últimos 90 Dias`, `Este Ano` ou intervalo `De / Até`).
- **Alerta de inadimplência** para receitas e despesas vencidas com atalho de filtro direto.
- **8 indicadores financeiros**: Receitas Recebidas (com variação MoM/PoP), Despesas Pagas (% da receita + variação), Saldo Líquido Realizado (**Margem Líquida %**), Previsão de Caixa Projetado, **Ticket Médio**, **Taxa de Recebimento (Adimplência)**, **Inadimplência** e **Cancelamentos & Perdas**.
- **Evolução do Fluxo de Caixa Mensal** (gráfico SVG de barras agrupadas + linha de saldo líquido + tooltips interativos) e **DRE Gerencial Simplificado** com Cobertura Rec/Desp e **PMR (Prazo Médio de Recebimento)**.
- **Gráfico de rosca (Donut SVG)** por forma de pagamento, **Categorias Financeiras (Centro de Custos)**, **Faturamento por Profissional / Especialidade**, **Particular vs. Convênios** e **Aging de Contas a Receber**.
- **Extrato detalhado** com filtros combinados, subtotais dinâmicos, baixa/reabertura, edição e **exportação CSV** (UTF-8 BOM compatível com Excel).

![Faturamento e Controle Financeiro](imagens/09_financeiro.png)

---

## 10. Usuários e Auditoria LGPD

Área restrita a administradores (`ADMIN`) para gerenciamento de contas, perfis de acesso (RBAC) e visualização da trilha de auditoria (`LogAuditoria`) de eventos sensíveis (logins, revelação de CPF, alterações clínicas e exportações financeiras).

![Gestão de Usuários e Auditoria LGPD](imagens/10_usuarios.png)

---

## 11. Perfil do Usuário e Arquivos

Página individual do perfil profissional permitindo visualizar dados cadastrais e anexar/baixar arquivos autenticados (foto de perfil, cópia de CRM/CREFITO, certificados e documentos em PDF ou imagem até 10 MB).

![Perfil do Usuário e Arquivos](imagens/11_usuario_perfil.png)
