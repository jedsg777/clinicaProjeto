# MedFlow — Plataforma Web On-Premise de Gestão Clínica, Operacional e Financeira

> **Projeto de Prática Profissional** — Curso Técnico Integrado em Informática para Internet  
> **Instituição:** IFRN — Campus São Paulo do Potengi (2026)  
> **Autor:** João Emanuel de Souza Gomes

Sistema web *on-premise* desenvolvido em **Python 3**, **Django 6.1**, **HTML5**, **CSS3 puro**, **JavaScript vanilla leve** (zero dependências de CDNs externos) e **SQLite (`db.sqlite3`)**, voltado à gestão clínica, operacional e financeira de pequenos consultórios e clínicas médicas em conformidade com a **LGPD (Lei nº 13.709/2018)**.

---

## Documentação e Manuais

| Documento | Descrição | Acesso |
| :--- | :--- | :--- |
| **Manual Técnico** | Arquitetura MVT, requisitos (RF/RNF), RBAC, rotas, segurança LGPD, deploy e troubleshooting | [docs/README.md](docs/README.md) |
| **Manual do Usuário (Markdown)** | Guia passo a passo ilustrado para recepcionistas, médicos, fisioterapeutas e gestores | [docs/manual_usuario.md](docs/manual_usuario.md) |
| **Manual do Usuário (Web / GitHub Pages)** | Versão HTML navegável pronta para publicação em **GitHub Pages** (`/docs`) | [docs/index.html](docs/index.html) |
| **Manual do Usuário (PDF)** | Versão pronta para impressão e testes de usabilidade | [docs/manual_usuario_medflow.pdf](docs/manual_usuario_medflow.pdf) |
| **Manual no Servidor da Aplicação** | Publicado diretamente na própria aplicação Django | `/manual/` e `/manual/pdf/` |
| **Diagramas (UML / ER / Fluxos)** | Casos de uso, estados do agendamento, modelo ER e arquitetura *on-premise* | [docs/diagramas/README.md](docs/diagramas/README.md) |
| **Galeria de Telas (Protótipos)** | Capturas atualizadas de todas as 16 telas do sistema | [docs/prototipos/README.md](docs/prototipos/README.md) |
| **Relatório Técnico (LaTeX / PDF ABNT)** | Relatório de Prática Profissional completo em LaTeX e PDF compilado | [relatorio_medflow.tex](docs/relatorio_latex/relatorio_medflow.tex) · [PDF](docs/relatorio_latex/relatorio_medflow.pdf) |
| **Roteiro de Testes de Usabilidade** | Anexos A–E sanitizados e prontos para impressão | [docs/teste_usabilidade_medflow.pdf](docs/teste_usabilidade_medflow.pdf) |

---

## Visão Rápida das Interfaces

| Painel de Atendimento | Prontuário Eletrônico (PEP) | Inteligência Financeira |
| :---: | :---: | :---: |
| ![Painel](docs/prototipos/imagens/02_painel.png) | ![Prontuário](docs/prototipos/imagens/04_paciente_detalhe.png) | ![Financeiro](docs/prototipos/imagens/09_financeiro.png) |

Veja todas as 11 telas em tamanho completo em **[docs/prototipos/README.md](docs/prototipos/README.md)**.

---

## Principais Módulos

- **Painel de Atendimento (`/`)**: indicadores do dia, cronograma diário, pacientes recentes com tags/comorbidades e atalhos rápidos.
- **Gestão de Pacientes e Prontuário Eletrônico — PEP (`/pacientes/`)**: validação matemática e mascaramento LGPD de CPF, revelação auditada do CPF, descrição clínica editável, seletores pesquisáveis via AJAX (tags, doenças CID-10 e medicamentos contínuos), linha do tempo PEP (restrita por RBAC) e **anexos autenticados em PDF e imagem** (com validação de assinatura binária até 10 MB).
- **Cronograma de Agendamentos (`/agendamentos/`)**: consultas presenciais com **bloqueio automático de conflitos** de profissional, sala e equipamento, fluxo de status e geração automática de lançamento financeiro.
- **Central de Lembretes Automáticos (`/lembretes/`)**: geração em lote para os próximos 7 dias e registro de disparo multicanal (WhatsApp, SMS, E-mail).
- **Catálogo Clínico (`/catalogo/`) & Salas e Equipamentos (`/recursos/`)**: CRUD completo de tags, doenças/comorbidades, medicamentos, consultórios e patrimônio clínico.
- **Financeiro e Inteligência Gerencial (`/financeiro/`)**: seletor global de período (`Todo o Período`, `Mês Atual`, `30d`, `90d`, `Este Ano`, `De/Até`), alerta de inadimplência, 8 KPIs (margem líquida, previsão de caixa, ticket médio, taxa de recebimento, inadimplência e cancelamentos), gráfico SVG mensal de fluxo de caixa com tooltips interativos, **DRE Gerencial Simplificado** (Cobertura Rec/Desp e PMR), gráfico donut por forma de pagamento, centros de custo por categoria, faturamento por profissional, Particular vs. Convênios, **Aging de recebíveis**, edição e **exportação CSV** compatível com Excel.
- **Usuários, Perfis e Auditoria LGPD (`/usuarios/`)**: RBAC (`ADMIN`, `MEDICO`, `FISIOTERAPEUTA`, `RECEPCIONISTA`), anexos de perfil profissional e trilha de auditoria (`LogAuditoria`).
- **Manual Integrado (`/manual/`)**: acesso direto ao Manual do Usuário e download do PDF pelo próprio servidor do sistema.

---

## Instalação Limpa (Passo a Passo)

### Pré-requisitos
- **Python 3.10+** (testado em Python 3.12 / 3.14) com módulo `venv` e `pip`.
- **Git** (opcional, para clonar o repositório).

### Linux / macOS

```bash
# 1. Acesse o diretório do projeto
cd clinicaProjeto

# 2. Crie e ative o ambiente virtual isolado
python3 -m venv .venv
source .venv/bin/activate

# 3. Instale as dependências (Django 6.1.2)
pip install -r requirements.txt

# 4. (Opcional) Configure variáveis de ambiente locais
cp .env.example .env

# 5. Aplique as migrações do banco SQLite
python manage.py migrate

# 6. Carregue o catálogo inicial e os dados de demonstração
python manage.py loaddata catalogo_inicial dados_demonstracao
# Alternativa com datas relativas ao dia atual:
# python manage.py popular_medflow

# 7. Execute a suíte de testes automatizados
python manage.py test

# 8. Inicie o servidor local
python manage.py runserver
```

### Windows (PowerShell)

```powershell
cd clinicaProjeto
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
python manage.py migrate
python manage.py loaddata catalogo_inicial dados_demonstracao
python manage.py test
python manage.py runserver
```

Acesse **`http://127.0.0.1:8000/`** (ou **`http://127.0.0.1:8000/manual/`** para abrir o Manual do Usuário).

---

## Variáveis de Ambiente e Deploy (HTTPS / Proxy Reverso)

O `config/settings.py` carrega automaticamente um arquivo `.env` local (quando presente) e respeita variáveis de ambiente do servidor de deploy:

| Variável | Padrão | Finalidade |
| :--- | :--- | :--- |
| `DJANGO_SECRET_KEY` | chave dev local | Chave criptográfica do Django (obrigatório trocar em produção) |
| `DJANGO_DEBUG` | `True` | Modo depuração (`False` em produção) |
| `DJANGO_ALLOWED_HOSTS` | `127.0.0.1,localhost,testserver` | Domínios/IPs permitidos separados por vírgula |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | derivado dos hosts | Origens confiáveis para CSRF (ex.: `https://clinica.seudominio.com`) |
| `DJANGO_SECURE_COOKIES` | `False` | Ativa `SESSION_COOKIE_SECURE` e `CSRF_COOKIE_SECURE` em HTTPS |
| `DJANGO_USE_X_FORWARDED_HOST` | `False` | Ativa uso de `X-Forwarded-Host` quando o proxy reescreve `Host` |

> `SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')` já vem ativo por padrão e domínios de plataformas comuns (Render, Railway, Fly.io, Heroku, Vercel e PythonAnywhere) são detectados automaticamente.

### Publicar o Manual do Usuário no GitHub Pages
1. No repositório do GitHub, acesse **Settings → Pages**.
2. Em **Source**, selecione **Deploy from a branch**, escolha a branch `main` e a pasta **`/docs`** (ou `/clinicaProjeto/docs` conforme a raiz do repositório).
3. Salve — o arquivo `docs/index.html` será publicado automaticamente como site do Manual do Usuário.

---

## Contas Iniciais (Ambiente de Demonstração)

| Perfil | Usuário | Senha |
| :--- | :--- | :--- |
| Administrador / Gestor | `admin` | `MedFlow@2026` |
| Médica (Cardiologia) | `dra.juliana` | `MedFlow@2026` |
| Médico (Endocrinologia) | `dr.renato` | `MedFlow@2026` |
| Recepcionista | `recepcao` | `MedFlow@2026` |

---

## Testes Automatizados

A suíte (`baseApp/tests.py`) contém **19 testes automatizados** validando autenticação, RBAC, CSRF local e atrás de proxy HTTPS (login `/entrar/` e `/admin/login/`), CPF/LGPD, prontuário, conflitos de agenda, lembretes, AJAX, upload seguro de PDFs/imagens, fixtures, motor analítico/CSV do módulo financeiro e rotas do manual integrado:

```bash
cd clinicaProjeto
python manage.py check
python manage.py test
```
