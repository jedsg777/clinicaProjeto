# Manual do Usuário — MedFlow

Guia prático passo a passo para recepcionistas, médicos, fisioterapeutas e administradores utilizarem o sistema **MedFlow** no dia a dia da clínica.

> **Versões disponíveis:**
> - **Web / GitHub Pages:** [`docs/index.html`](index.html)
> - **No servidor do sistema:** rota `/manual/` (botão **Manual** no rodapé/barra superior)
> - **Versão para impressão (PDF):** [`manual_usuario_medflow.pdf`](manual_usuario_medflow.pdf)

---

## Sumário

1. [Primeiros Passos e Acesso ao Sistema](#1-primeiros-passos-e-acesso-ao-sistema)
2. [Painel de Atendimento](#2-painel-de-atendimento)
3. [Gestão de Pacientes e Privacidade (LGPD)](#3-gestão-de-pacientes-e-privacidade-lgpd)
4. [Ficha Clínica, Tags, Medicamentos, PEP e Anexos](#4-ficha-clínica-tags-medicamentos-pep-e-anexos)
5. [Cronograma de Agendamentos](#5-cronograma-de-agendamentos)
6. [Central de Lembretes Automáticos](#6-central-de-lembretes-automáticos)
7. [Catálogo Clínico e Salas & Equipamentos](#7-catálogo-clínico-e-salas--equipamentos)
8. [Financeiro, Cobranças em Atraso e Relatórios](#8-financeiro-cobranças-em-atraso-e-relatórios)
9. [Usuários, Meu Perfil e Auditoria LGPD](#9-usuários-meu-perfil-e-auditoria-lgpd)
10. [Perguntas Frequentes (FAQ)](#10-perguntas-frequentes-faq)

---

## 1. Primeiros Passos e Acesso ao Sistema

O **MedFlow** é acessado diretamente pelo navegador da clínica (computador, notebook ou celular na rede local). Todas as áreas são protegidas por login individual.

![Tela de Login do MedFlow](prototipos/imagens/01_login.png)

### Como entrar
1. Abra o endereço do MedFlow no navegador.
2. Digite seu **Usuário** e sua **Senha** fornecidos pela administração da clínica.
3. Clique em **Entrar no Sistema**.

### Perfis de acesso (o que cada cargo pode fazer)

| Perfil | O que pode acessar |
| :--- | :--- |
| **Recepcionista** | Painel, Pacientes (cadastro, descrição, tags, anexos), Cronograma, Lembretes, Catálogo, Salas & Equipamentos, Financeiro e próprio perfil. *Não acessa o Prontuário Eletrônico (PEP) nem a gestão de usuários.* |
| **Médico(a) / Fisioterapeuta** | Tudo que a recepção acessa **+ Prontuário Eletrônico do Paciente (PEP)** (anamneses, evoluções, diagnósticos e prescrições). |
| **Administrador / Gestor** | Acesso completo a todos os módulos, incluindo **Usuários** e a **Trilha de Auditoria LGPD**. |

> **Dica de segurança:** Ao terminar seu turno, clique em **Sair** no canto superior direito. Por segurança, a sessão expira automaticamente após 8 horas de inatividade.

---

## 2. Painel de Atendimento

Logo após entrar, você visualiza o **Painel de Atendimento**, com um resumo imediato do dia:

![Painel de Atendimento](prototipos/imagens/02_painel.png)

- **Cartões do topo:** mostram quantos pacientes estão cadastrados, quantas consultas existem hoje, quantas já estão confirmadas e quantos lembretes aguardam envio.
- **Cronograma de Hoje:** lista as consultas do dia com horário, paciente, profissional, sala e botão **Detalhes**.
- **Pacientes Recentes:** atalho rápido para agendar uma consulta (`+ Agendar`) ou abrir a ficha (`Perfil`).
- **Recursos Rápidos:** botões diretos para Lembretes, Catálogo Clínico, Salas & Equipamentos e Faturamento.

---

## 3. Gestão de Pacientes e Privacidade (LGPD)

Acesse **Pacientes** na barra superior para consultar, buscar ou cadastrar pacientes.

![Gestão de Pacientes](prototipos/imagens/03_pacientes.png)

### Como localizar um paciente
1. Na barra de busca, digite qualquer parte do **nome**, **CPF**, **telefone**, **e-mail**, **tag** (ex.: `Hipertenso`) ou **doença**.
2. Opcionalmente, filtre por uma **Tag** ou **Doença** específica nos menus ao lado.
3. Clique em **Pesquisar**.

### Como cadastrar um novo paciente
1. Clique em **+ Novo Paciente** no topo direito.
2. Preencha os dados obrigatórios (**Nome Completo**, **CPF válido**, **Data de Nascimento** e **Telefone**).
3. Informe convênio, tipo sanguíneo, alergias, descrição clínica e marque tags/comorbidades/medicamentos se desejar.
4. Clique em **Salvar**.

### Como consultar o CPF completo (LGPD)
Por proteção de dados (LGPD), o CPF aparece **mascarado** (`***.982.247-**`) na listagem e na abertura do perfil.
1. Abra o perfil do paciente clicando no nome dele ou em **Perfil / PEP**.
2. No cartão superior, ao lado do CPF mascarado, clique em **Revelar CPF (Auditado)**.
3. O CPF completo será exibido imediatamente e o acesso ficará registrado na trilha de auditoria.

---

## 4. Ficha Clínica, Tags, Medicamentos, PEP e Anexos

Ao abrir o perfil de um paciente, a tela se divide em duas colunas principais: **Ficha Clínica** à esquerda e **Prontuário Eletrônico (PEP)** à direita.

![Perfil do Paciente e Prontuário Eletrônico](prototipos/imagens/04_paciente_detalhe.png)

### Como atualizar alergias, tags, doenças e medicamentos contínuos
1. **Tag rápida (topo):** para aplicar uma sinalização imediatamente (ex.: `Prioritário`, `Hipertenso`, `Gestante`), digite o nome no campo **Adicionar Tag Rápida**, escolha a cor e clique em **+ Aplicar Tag**. Para remover uma tag ativa, clique no **`×`** dentro dela.
2. **Descrição e Alergias:** edite os campos **Descrição Clínica (Editável)** e **Alergias Conhecidas** na coluna esquerda.
3. **Seletores pesquisáveis (Tags, Doenças/Comorbidades e Medicamentos de Uso Contínuo):**
   - Digite o nome do item (ex.: `Loratadina` ou `Prioritário`) no campo de busca do bloco correspondente.
   - Clique em **+ Adicionar** ao lado do item encontrado (ou em **+ Criar e adicionar** caso ele ainda não exista no catálogo).
   - Para retirar um item já selecionado, clique em **Remover** ou no **`×`** do chip colorido.
4. Ao finalizar, clique em **Salvar Alterações Clínicas** no final do formulário da esquerda para gravar todas as mudanças.

### Como registrar um atendimento no Prontuário Eletrônico (PEP)
*Disponível para Médicos, Fisioterapeutas e Administradores.*
1. Na coluna direita (**Novo Registro no Prontuário Eletrônico**), escolha o **Tipo de Registro** (`Anamnese / Consulta`, `Evolução Clínica`, `Prescrição Médica`, `Exame` ou `Atestado`).
2. Preencha **Queixa Principal / Título** e **Descrição Clínica / Anamnese**.
3. Opcionalmente, vincule **Doenças / Diagnósticos** (que são sincronizados automaticamente com a ficha do paciente), **Medicamentos Prescritos**, **Posologia** e **Conduta**.
4. Clique em **Registrar no Prontuário**. O registro aparecerá na **Linha do Tempo do Prontuário (PEP)** logo abaixo.

### Como anexar exames, receitas ou imagens ao paciente
1. Role até a seção **Documentos e Imagens (PDFs e Imagens)** na parte inferior do perfil.
2. Informe um **Título**, escolha a **Categoria** (`Exame / Laudo`, `Receita / Prescrição`, `Imagem Clínica`, `Documento Pessoal` ou `Outro`) e selecione um arquivo **PDF, PNG, JPG, WEBP ou GIF** (até **10 MB**).
3. Clique em **Enviar Arquivo**. Os anexos ficam disponíveis para visualização e download apenas para usuários autenticados.

---

## 5. Cronograma de Agendamentos

Acesse **Cronograma** na barra superior para visualizar todas as consultas e acompanhar o fluxo de atendimento.

![Cronograma de Agendamentos](prototipos/imagens/05_cronograma.png)

### Como marcar uma nova consulta
1. Clique em **+ Novo Agendamento** (disponível na barra superior de qualquer tela ou no topo do Cronograma).
2. Selecione o **Paciente** e o **Médico / Especialista Responsável**.
3. Preencha o **Motivo / Especialidade da Consulta**, a **Sala Alocada** e, se necessário, o **Equipamento Reservado**.
4. Escolha a **Data e Horário**, a **Duração Estimada (min)** e o **Valor da Consulta (R\$)**.
5. Clique em **Confirmar e Agendar Consulta**.

> **Proteção automática contra conflitos:** se o profissional, a sala ou o equipamento escolhido já estiverem ocupados naquele intervalo de horário, o sistema exibirá um aviso claro e impedirá o duplo agendamento.
>
> **Integração financeira automática:** sempre que o valor da consulta for maior que zero, o MedFlow cria automaticamente o lançamento de receita pendente na aba **Financeiro**.

### Como filtrar e atualizar o status da consulta
- Use as abas rápidas **Hoje**, **Amanhã**, **Próximos 7 Dias**, **Futuras** ou **Todas as Datas**, além do filtro de status e busca por nome.
- Na coluna **Ações Rápidas**, acompanhe o ciclo de atendimento em um clique:
  - **Confirmar** (`Agendado` → `Confirmado`)
  - **Iniciar** (`Confirmado` → `Em Atendimento`)
  - **Concluir** (`Em Atendimento` → `Concluído`)
  - **Editar** para alterar horário, sala, equipamento, valor ou cancelar.

---

## 6. Central de Lembretes Automáticos

Acesse **Lembretes** na barra superior para reduzir faltas e confirmar consultas com os pacientes.

![Central de Lembretes Automáticos](prototipos/imagens/06_lembretes.png)

1. Clique em **Gerar Lembretes para Próximos 7 Dias** para criar automaticamente notificações para todas as consultas da semana que ainda não possuem lembrete.
2. Filtre por **Status** (`Pendente`, `Enviado`, `Falha`) ou **Canal** (`WhatsApp`, `SMS`, `E-mail`).
3. Clique em **Disparar Agora** (ou **Reenviar**) para registrar o envio com data e hora.

---

## 7. Catálogo Clínico e Salas & Equipamentos

### Catálogo Clínico (`Catálogo`)
Centraliza os cadastros reutilizáveis usados nos pacientes e prontuários, organizados em três abas: **Tags Clínicas**, **Doenças / Comorbidades (CID-10)** e **Medicamentos**.

![Catálogo Clínico](prototipos/imagens/07_catalogo.png)

- Use o formulário lateral direito para adicionar rapidamente um novo item ou os botões **Editar** / **Excluir** na tabela.

### Salas e Equipamentos (`Salas & Equip.`)
Permite cadastrar consultórios, salas de exame/fisioterapia e aparelhos médicos (com patrimônio e sala padrão), marcando se estão ativos/disponíveis para seleção na agenda.

![Salas e Equipamentos](prototipos/imagens/08_salas_equipamentos.png)

---

## 8. Financeiro, Cobranças em Atraso e Relatórios

Acesse **Financeiro** na barra superior para acompanhar o caixa, a rentabilidade e as contas a receber e a pagar da clínica.

![Faturamento e Controle Financeiro](prototipos/imagens/09_financeiro.png)

### Visão geral dos indicadores
- **Período de análise:** clique em **Todo o Período**, **Mês Atual**, **Últimos 30 Dias**, **Últimos 90 Dias**, **Este Ano** ou informe um intervalo **De / até** e clique em **Aplicar**. Todos os cartões, gráficos e tabelas se atualizam para o período escolhido.
- **Cartões principais:** mostram **Receitas Recebidas (Caixa)**, **Despesas Pagas**, **Saldo Líquido Realizado** (com **Margem Líquida %**) e **Previsão de Caixa (Projetado)** considerando o que ainda vai entrar e sair.
- **Indicadores gerenciais:** exibem **Ticket Médio**, **Taxa de Recebimento (Adimplência)**, **Inadimplência (Vencidas)** e **Cancelamentos & Perdas**.
- **Gráficos e DRE:**
  - Passe o mouse sobre as barras do gráfico **Evolução do Fluxo de Caixa Mensal** para ver detalhes de cada mês.
  - Consulte o **DRE Gerencial**, o gráfico de **Formas de Pagamento**, os **Centros de Custos (Categorias)**, o **Faturamento por Profissional**, **Particular vs. Convênios** e o **Aging de Contas a Receber**.

### Como localizar e dar baixa em uma cobrança vencida (ou pendente)
1. Se houver contas vencidas no período, uma faixa vermelha de **Atenção** aparece no topo do Financeiro — clique em **Ver contas em atraso →** (ou selecione **Em Atraso (Vencidos)** no filtro de status do **Extrato de Lançamentos**).
2. Localize a cobrança desejada na tabela.
3. Clique no botão verde **Confirmar Pagto** para dar baixa e registrar o recebimento na data atual.
4. Caso precise corrigir valor, categoria, data ou forma de pagamento, clique em **Editar**. Para cancelar um título, use **Cancelar** (e **Reabrir** caso precise voltar para pendente).

### Como registrar um lançamento manual ou exportar planilha
- **Novo lançamento:** clique em **+ Novo Lançamento**, escolha se é **Receita** ou **Despesa**, selecione a **Categoria**, informe descrição, valor, forma de pagamento, status e vencimento, e clique em **Salvar**.
- **Exportar para Excel:** aplique os filtros desejados e clique em **Exportar CSV** no topo direito. O arquivo gerado abre diretamente no Microsoft Excel e no LibreOffice Calc com acentuação correta.

---

## 9. Usuários, Meu Perfil e Auditoria LGPD

### Meu Perfil e Meus Arquivos
Qualquer usuário pode clicar no próprio nome no canto superior direito para visualizar seu perfil e anexar documentos pessoais ou profissionais (como **Foto de Perfil**, **Registro CRM/CREFITO** ou **Certificados** em PDF/imagem até 10 MB).

![Perfil do Usuário e Arquivos](prototipos/imagens/11_usuario_perfil.png)

### Gestão de Usuários e Auditoria LGPD *(somente Administradores)*
Na aba **Usuários**, o gestor pode:
- Cadastrar novas contas (**+ Cadastrar Novo Usuário**) definindo o cargo (`Administrador`, `Médico`, `Fisioterapeuta`, `Recepcionista`), especialidade e registro profissional.
- Editar dados, redefinir senhas ou ativar/desativar acessos.
- Acompanhar em tempo real a **Trilha de Auditoria (LGPD)** com registro de logins, revelação de CPFs, alterações clínicas e exportações financeiras.

![Gestão de Usuários e Auditoria LGPD](prototipos/imagens/10_usuarios.png)

---

## 10. Perguntas Frequentes (FAQ)

- **Não consigo cadastrar um paciente — aparece erro de CPF:** verifique se os 11 dígitos estão corretos e se o CPF já não está cadastrado em outro paciente.
- **O sistema bloqueou meu agendamento:** o médico, a sala ou o equipamento selecionado já possui outra consulta no mesmo horário. Altere o horário, a sala ou o equipamento e tente novamente.
- **Não vejo o botão para registrar no Prontuário Eletrônico (PEP):** por sigilo clínico (LGPD), apenas perfis **Médico(a)**, **Fisioterapeuta** e **Administrador** têm acesso ao PEP.
- **O envio de um anexo falhou:** confirme que o arquivo é um **PDF** ou imagem (**PNG, JPG, WEBP ou GIF**) real e tem no máximo **10 MB**.
- **Fui desconectado automaticamente:** por segurança, sessões expiram após 8 horas. Basta fazer login novamente.
