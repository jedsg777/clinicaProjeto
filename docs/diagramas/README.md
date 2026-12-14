# Diagramas de Arquitetura, Comportamento e Dados — MedFlow

Diagramas atualizados refletindo a arquitetura *on-premise*, os atores e casos de uso, o ciclo de estados de um agendamento, o modelo entidade-relacionamento (14 entidades) e o fluxo operacional/financeiro do **MedFlow**.

---

## 1. Arquitetura On-Premise

```mermaid
flowchart TB
    Browser["Navegador Local / HTTPS Proxy"] -->|"HTTP/HTTPS + CSRF + Session"| Django["Django 6.1 (config / baseApp)"]
    Django --> Views["Views & RBAC Decorators (security.py)"]
    Views --> Forms["Formulários & Validadores CPF / Magic Bytes"]
    Views --> FinStats["Motor Analítico Financeiro (financeiro_stats.py)"]
    Views --> Templates["Templates Django + SVG Nativo + CSS Puro"]
    Views --> Manual["Manual do Usuário Integrado (/manual/)"]
    Templates --> Assets["JS Vanilla Leve (AJAX Picker / Tooltips SVG)"]
    Views --> ORM["Django ORM"]
    ORM --> SQLite[("SQLite Local (db.sqlite3)")]
    Views --> Media[("Anexos Locais Protegidos (media/)")]
```

---

## 2. Diagrama de Casos de Uso (Atores e Permissões)

```mermaid
flowchart LR
    Recep["Recepcionista"]
    Med["Médico / Fisioterapeuta"]
    Admin["Administrador / Gestor"]

    UC_Login(["Autenticação & CSRF (/entrar/)"])
    UC_Pac(["Gerenciar Pacientes, Tags, Anexos e CPF Auditado"])
    UC_Ag(["Agendar Consultas, Salas, Equipamentos e Lembretes"])
    UC_Cat(["Gerenciar Catálogo Clínico"])
    UC_Fin(["Gerenciar Financeiro, DRE, Inadimplência e CSV"])
    UC_PEP(["Registrar Prontuário Eletrônico (PEP)"])
    UC_Adm(["Gerenciar Usuários (RBAC) e Auditoria LGPD"])

    Recep --> UC_Login
    Med --> UC_Login
    Admin --> UC_Login

    Recep --> UC_Pac
    Recep --> UC_Ag
    Recep --> UC_Cat
    Recep --> UC_Fin

    Med --> UC_Pac
    Med --> UC_Ag
    Med --> UC_Cat
    Med --> UC_Fin
    Med --> UC_PEP

    Admin --> UC_Pac
    Admin --> UC_Ag
    Admin --> UC_Cat
    Admin --> UC_Fin
    Admin --> UC_PEP
    Admin --> UC_Adm
```

---

## 3. Diagrama de Estados do Agendamento

```mermaid
stateDiagram-v2
    [*] --> Agendado
    Agendado --> Confirmado : Confirmar
    Agendado --> Cancelado : Cancelar
    Confirmado --> EmAtendimento : Iniciar
    Confirmado --> Cancelado : Cancelar
    EmAtendimento --> Concluido : Concluir
    Concluido --> [*]
    Cancelado --> [*]
```

---

## 4. Modelo Entidade-Relacionamento (Banco SQLite)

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

## 5. Fluxo Operacional e Financeiro

```mermaid
flowchart LR
    A["Cadastro de Paciente\n(CPF validado + LGPD)"] --> B["Agendamento de Consulta\n(Validação Anti-Conflito:\nProfissional, Sala e Equip.)"]
    B --> C["Lembrete Automático\n(WhatsApp / SMS / E-mail)"]
    B --> D["Lançamento Financeiro Automático\n(Receita Pendente + Categoria)"]
    B --> E["Atendimento & PEP\n(Anamnese, CID-10, Prescrição)"]
    D --> F["Baixa / Conciliação\n(Pago, Em Atraso ou Cancelado)"]
    F --> G["Inteligência Financeira\n(DRE, Fluxo Mensal, Donut,\nAging e Exportação CSV)"]
```
