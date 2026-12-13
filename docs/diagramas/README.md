# Diagramas de Arquitetura e Dados — MedFlow

Este documento reúne os diagramas arquiteturais, de modelo de dados e de fluxo operacional do **MedFlow**.

## 1. Arquitetura On-Premise

```mermaid
flowchart TB
    Browser["Navegador Local (Clínica)"] -->|"HTTP/HTTPS + CSRF + Session"| Django["Django 6.1 (config / baseApp)"]
    Django --> Views["Views & Decorators RBAC (security.py)"]
    Views --> Forms["Formulários & Validadores CPF/Arquivos"]
    Views --> FinStats["Motor Analítico Financeiro (financeiro_stats.py)"]
    Views --> Templates["Templates Django + SVG Nativo + CSS Puro"]
    Templates --> Assets["Static JS Leve (AJAX Picker / Tooltips)"]
    Views --> ORM["Django ORM"]
    ORM --> SQLite[("SQLite Local (db.sqlite3)")]
    Views --> Media[("Armazenamento Local Protegido (media/)")]
```

---

## 2. Modelo Entidade-Relacionamento (Banco de Dados)

```mermaid
erDiagram
    User ||--|| PerfilUsuario : "possui"
    PerfilUsuario ||--o{ AnexoUsuario : "anexa"
    User ||--o{ Agendamento : "atende"
    User ||--o{ RegistroProntuario : "registra"
    User ||--o{ LogAuditoria : "audita"

    Paciente ||--o{ Agendamento : "agenda"
    Paciente ||--o{ RegistroProntuario : "historico"
    Paciente ||--o{ LancamentoFinanceiro : "fatura"
    Paciente ||--o{ AnexoPaciente : "documentos"
    Paciente }o--o{ Tag : "classificado"
    Paciente }o--o{ Doenca : "comorbidades"
    Paciente }o--o{ Medicamento : "uso_continuo"

    Sala ||--o{ Equipamento : "padrao"
    Sala ||--o{ Agendamento : "alocada"
    Equipamento ||--o{ Agendamento : "reservado"

    Agendamento ||--o{ Lembrete : "notifica"
    Agendamento ||--o| LancamentoFinanceiro : "gera"
    Agendamento ||--o{ RegistroProntuario : "vincula"

    RegistroProntuario }o--o{ Doenca : "diagnostica"
    RegistroProntuario }o--o{ Medicamento : "prescreve"
```

---

## 3. Fluxo Operacional e Financeiro

```mermaid
flowchart LR
    A["Cadastro de Paciente\n(CPF validado + LGPD)"] --> B["Agendamento de Consulta\n(Validação Anti-Conflito:\nProfissional, Sala e Equip.)"]
    B --> C["Lembrete Automático\n(WhatsApp / SMS / E-mail)"]
    B --> D["Lançamento Financeiro Automático\n(Receita Pendente + Categoria)"]
    B --> E["Atendimento & PEP\n(Anamnese, CID-10, Prescrição)"]
    D --> F["Baixa / Conciliação\n(Pago, Em Atraso ou Cancelado)"]
    F --> G["Inteligência Financeira\n(DRE, Fluxo Mensal, Donut,\nAging e Exportação CSV)"]
```
