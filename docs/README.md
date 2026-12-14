# Manual Técnico — MedFlow

Documentação técnica completa do sistema **MedFlow** (*Plataforma Web On-Premise de Gestão Clínica, Operacional e Financeira*), desenvolvida no âmbito da Prática Profissional do Curso Técnico Integrado em Informática para Internet do **IFRN — Campus São Paulo do Potengi** (2026).

## Navegação

- **[README Principal](../README.md)** — Visão geral, instalação limpa passo a passo e contas de demonstração.
- **[Manual do Usuário (Markdown)](manual_usuario.md)** · **[HTML / GitHub Pages](index.html)** · **[PDF para Impressão](manual_usuario_medflow.pdf)**
- **[Diagramas (Casos de Uso, Estados, ER e Arquitetura)](diagramas/README.md)**
- **[Galeria de Capturas de Tela (Protótipos)](prototipos/README.md)**
- **[Relatório Técnico ABNT/IFRN (LaTeX)](relatorio_latex/relatorio_medflow.tex)** · **[PDF Compilado](relatorio_latex/relatorio_medflow.pdf)**
- **[Roteiro de Testes de Usabilidade (Anexos A–E)](teste_usabilidade_medflow.pdf)**

---

## 1. Arquitetura e Pilha Tecnológica

O MedFlow segue o padrão arquitetural **MVT (Model–View–Template)** do Django, projetado para operar **100% localmente (*on-premise*)** sem dependência de serviços de nuvem ou CDNs externas:

| Camada | Tecnologia / Arquivo | Papel |
| :--- | :--- | :--- |
| Linguagem & Runtime | Python 3.10+ (ambiente virtual `venv`) | Lógica de negócio, validadores e testes |
| Framework Web | Django `6.1.2` (`config/`, `baseApp/`) | ORM, rotas, autenticação, sessões, CSRF e templates |
| Banco de Dados | SQLite (`db.sqlite3`) | Persistência relacional transacional em arquivo único local |
| Interface | HTML5 + CSS3 puro (`static/css/medflow.css`) | Design system próprio inspirado em Material UI, responsivo e *offline* |
| Interatividade | JavaScript vanilla (`medflow_ajax.js`, `medflow_financeiro.js`) | Seletores pesquisáveis via AJAX e tooltips interativos nos gráficos SVG |
| Motor Financeiro | `baseApp/financeiro_stats.py` | Cálculo de KPIs, variações MoM/PoP, DRE, aging e geometria SVG |
| Mídia Protegida | `media/anexos/` + `FileResponse` autenticado | Armazenamento local de PDFs e imagens sem exposição pública direta |

---

## 2. Requisitos Implementados

### 2.1 Requisitos Funcionais (RF01–RF14)

| Código | Nome | Implementação no Sistema |
| :---: | :--- | :--- |
| **RF01** | Autenticação e Sessão | `login_view` (`@ensure_csrf_cookie`), `logout_view`, `@login_required`, expiração de 8h |
| **RF02** | Controle de Permissões (RBAC) | `PerfilUsuario` (`ADMIN`, `MEDICO`, `FISIOTERAPEUTA`, `RECEPCIONISTA`) + decorators em `security.py` |
| **RF03** | Painel de Atendimento | `painel_view`: 4 KPIs diários, cronograma do dia, pacientes recentes e atalhos |
| **RF04** | Gestão de Pacientes e CPF | Validação matemática de CPF (`validators.py`), formatação e mascaramento LGPD nas listagens |
| **RF05** | Descrição e Tags Editáveis (AJAX) | `/api/catalogo/<tipo>/` e `/api/catalogo/<tipo>/criar/` + `medflow_ajax.js` com `X-CSRFToken` |
| **RF06** | Prontuário Eletrônico (PEP) | `RegistroProntuario`, `@prontuario_required`, sincronização de diagnósticos CID-10 e linha do tempo |
| **RF07** | Anexos em PDF e Imagem | `AnexoPaciente` e `AnexoUsuario` com validação de *magic bytes* até 10 MB e entrega autenticada |
| **RF08** | Agendamento sem Conflitos | `Agendamento.clean()` bloqueando sobreposição para profissional, sala e equipamento |
| **RF09** | Fluxo de Status da Consulta | Transições rápidas (`Agendado → Confirmado → Em Atendimento → Concluído` ou `Cancelado`) |
| **RF10** | Catálogo Clínico | CRUD completo de `Tag`, `Doenca` (CID-10) e `Medicamento` |
| **RF11** | Salas e Equipamentos | CRUD de `Sala` e `Equipamento` com controle de disponibilidade sincronizado à agenda |
| **RF12** | Central de Lembretes | Geração em lote para os próximos 7 dias e registro de disparo multicanal (`WhatsApp`, `SMS`, `E-mail`) |
| **RF13** | Controle e Inteligência Financeira | Geração automática de receita na consulta, categorias/despesas, 8 KPIs, DRE, gráficos SVG, aging, edição e exportação CSV |
| **RF14** | Usuários e Auditoria LGPD | CRUD de usuários restrito a `ADMIN` e `LogAuditoria` registrando ações sensíveis |

### 2.2 Requisitos Não Funcionais (RNF01–RNF07)

| Código | Nome | Diretriz Atendida |
| :---: | :--- | :--- |
| **RNF01** | Arquitetura *On-Premise* | Opera integralmente na rede local sem CDNs ou serviços externos obrigatórios |
| **RNF02** | Pilha Tecnológica | Python 3, Django 6.1 (MVT), HTML5, CSS3, JavaScript vanilla e SQLite |
| **RNF03** | Persistência & Fixtures | SQLite protegido no `.gitignore` + `catalogo_inicial.json`, `dados_demonstracao.json` e `popular_medflow` |
| **RNF04** | Segurança e LGPD | CSRF em todos os `POST` (com suporte a proxy HTTPS), `X-Frame-Options: DENY`, `nosniff`, `SESSION_COOKIE_HTTPONLY`, mascaramento de CPF e auditoria |
| **RNF05** | Segurança de Uploads | Aceita somente PDF, PNG, JPG, GIF e WEBP (≤ 10 MB) com validação de assinatura binária |
| **RNF06** | Usabilidade e Idioma | Interface responsiva inteiramente em `pt-br` baseada na ISO 9241-11 + Manual do Usuário integrado (`/manual/`) |
| **RNF07** | Testabilidade | Suíte de 19 testes automatizados (`manage.py test`) validada em instalação limpa |

---

## 3. Matriz de Permissões (RBAC)

| Cargo (`PerfilUsuario.cargo`) | Painel, Pacientes, Agenda, Catálogo, Recursos, Lembretes e Financeiro | Prontuário Eletrônico (PEP) | Gestão de Usuários & Auditoria LGPD | Anexos de Perfil de Usuário |
| :--- | :---: | :---: | :---: | :---: |
| `ADMIN` | Sim | Sim | Sim | Todos os perfis |
| `MEDICO` | Sim | Sim | Não | Próprio perfil |
| `FISIOTERAPEUTA` | Sim | Sim | Não | Próprio perfil |
| `RECEPCIONISTA` | Sim | Não | Não | Próprio perfil |

---

## 4. Mapa de Rotas Principais (`baseApp/urls.py`)

| Grupo | Rotas | Proteção |
| :--- | :--- | :--- |
| Autenticação & Manual | `/entrar/`, `/sair/`, `/manual/`, `/manual/pdf/` | Pública / CSRF |
| Painel | `/` | `@login_required` |
| Pacientes & PEP | `/pacientes/`, `/pacientes/novo/`, `/pacientes/<id>/`, `/pacientes/<id>/editar/`, `/pacientes/<id>/clinico/`, `/pacientes/<id>/tag-rapida/`, `/pacientes/<id>/prontuario/novo/` | `@login_required` (`@prontuario_required` no PEP) |
| Anexos | `/pacientes/<id>/anexos/novo/`, `/pacientes/anexos/<id>/arquivo/`, `/usuarios/<id>/anexos/novo/`, `/usuarios/anexos/<id>/arquivo/` | `@login_required` + validação de dono/admin |
| Agenda & Lembretes | `/agendamentos/`, `/agendamentos/novo/`, `/agendamentos/<id>/editar/`, `/agendamentos/<id>/status/`, `/lembretes/`, `/lembretes/gerar/`, `/lembretes/<id>/disparar/` | `@login_required` |
| Catálogo & Recursos | `/catalogo/`, `/catalogo/{tags,doencas,medicamentos}/...`, `/recursos/`, `/recursos/{salas,equipamentos}/...` | `@login_required` |
| Financeiro | `/financeiro/`, `/financeiro/novo/`, `/financeiro/<id>/editar/`, `/financeiro/<id>/status/`, `/financeiro/exportar-csv/` | `@login_required` |
| Administração & LGPD | `/usuarios/`, `/usuarios/novo/`, `/usuarios/<id>/editar/`, `/usuarios/<id>/perfil/`, `/admin/` | `@admin_required` / Django Staff |
| API AJAX | `/api/catalogo/<tipo>/`, `/api/catalogo/<tipo>/criar/` | `@login_required` + `X-CSRFToken` |

---

## 5. Motor Analítico Financeiro (`baseApp/financeiro_stats.py`)

Principais fórmulas utilizadas no painel `/financeiro/`:

- **Saldo Líquido Realizado:** `Receitas Pagas − Despesas Pagas`
- **Saldo Projetado (Previsão de Caixa):** `Saldo Realizado + Receitas Pendentes − Despesas Pendentes`
- **Margem Líquida (%):** `(Saldo Realizado / Receitas Pagas) × 100`
- **Índice de Despesas (%):** `(Despesas Pagas / Receitas Pagas) × 100`
- **Razão de Cobertura:** `Receitas Pagas / Despesas Pagas`
- **Ticket Médio:** média de `valor` entre receitas ativas (`PAGO` e `PENDENTE`)
- **Taxa de Recebimento (Adimplência):** `(Receitas Pagas / Receita Líquida Faturada) × 100`
- **Inadimplência:** soma de receitas com `status = 'PENDENTE'` e `data_vencimento < hoje`
- **PMR (Prazo Médio de Recebimento):** média de `(data_pagamento − data_vencimento)` em dias nas receitas pagas
- **Aging de Recebíveis:** faixas `> 30d vencidas`, `1–30d vencidas`, `vencem em até 7d` e `a vencer (> 7d)`

---

## 6. Instalação Limpa, Deploy e Manutenção

### 6.1 Verificação de Instalação Limpa

```bash
cd clinicaProjeto
python3 -m venv .venv
source .venv/bin/activate          # Windows: .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py check
python manage.py migrate
python manage.py loaddata catalogo_inicial dados_demonstracao
python manage.py test
```

### 6.2 Deploy em Produção (HTTPS / Proxy Reverso)

No servidor de produção (Render, Railway, Fly.io, PythonAnywhere, Nginx ou Caddy):

1. Defina `DJANGO_SECRET_KEY` (string aleatória longa) e `DJANGO_DEBUG=False`.
2. Informe seu domínio em `DJANGO_ALLOWED_HOSTS` (ex.: `medflow.seudominio.com`). O `settings.py` deriva automaticamente `https://medflow.seudominio.com` em `CSRF_TRUSTED_ORIGINS` (também configurável explicitamente via `DJANGO_CSRF_TRUSTED_ORIGINS`).
3. `SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')` já reconhece conexões HTTPS terminadas em proxy reverso.
4. Ative `DJANGO_SECURE_COOKIES=True` apenas quando o servidor for acessado exclusivamente por **HTTPS** (em rede local HTTP mantenha `False`).

### 6.3 Backup e Solução de Problemas (Troubleshooting)

- **Backup local:** copie periodicamente o arquivo `clinicaProjeto/db.sqlite3` e o diretório `clinicaProjeto/media/` para mídia externa/segura.
- **Erro 403 CSRF ao fazer login em deploy:** verifique se o domínio está em `DJANGO_ALLOWED_HOSTS` e `DJANGO_CSRF_TRUSTED_ORIGINS` (com prefixo `https://`), e se o proxy encaminha `X-Forwarded-Proto: https`. Se o proxy reescrever o cabeçalho `Host`, defina `DJANGO_USE_X_FORWARDED_HOST=True`.
- **Resetar banco de demonstração:** apague `db.sqlite3` e execute novamente `python manage.py migrate` e `python manage.py loaddata catalogo_inicial dados_demonstracao`.

---

## 7. Estrutura de Diretórios

```text
clinicaProjeto/
├── config/                    # settings.py (env/CSRF/static), urls.py, wsgi.py, asgi.py
├── baseApp/
│   ├── models.py              # 14 modelos clínicos, operacionais, financeiros e LGPD
│   ├── financeiro_stats.py    # Motor de KPIs, DRE, aging e gráficos SVG
│   ├── views.py               # Views HTML, endpoints AJAX, CSV e /manual/
│   ├── forms.py               # Formulários com MaterialFormMixin
│   ├── security.py            # RBAC decorators e auditoria LGPD
│   ├── validators.py          # CPF (validação/mascaramento) e magic bytes PDF/imagem
│   ├── migrations/            # 0001_initial, 0002_anexos, 0003_categoria_observacoes
│   ├── fixtures/              # catalogo_inicial.json e dados_demonstracao.json
│   ├── management/commands/   # popular_medflow.py
│   └── tests.py               # Suíte automatizada (19 testes)
├── templates/                 # Templates HTML (Material UI próprio + manual/usuario.html)
├── static/                    # medflow.css, medflow_ajax.js, medflow_financeiro.js
└── docs/
    ├── README.md              # Este Manual Técnico
    ├── index.html             # Manual do Usuário (HTML / GitHub Pages)
    ├── manual_usuario.md      # Manual do Usuário (Markdown)
    ├── manual_usuario_medflow.pdf
    ├── teste_usabilidade_medflow.pdf
    ├── diagramas/README.md    # Diagramas Mermaid (Casos de Uso, Estados, ER, Arquitetura)
    └── prototipos/            # Galeria e 11 capturas de tela (imagens/)
```
