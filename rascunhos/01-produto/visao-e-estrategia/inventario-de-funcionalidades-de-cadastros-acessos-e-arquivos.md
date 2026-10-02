---
tipo: produto
status: rascunho
modulo:
  - estrutura-organizacional
  - usuarios
  - arquivos
area: produto
atualizado_em: 2026-10-02
aprovado_por:
aprovado_em:
tags:
  - tipo/produto
  - status/rascunho
  - area/produto
  - modulo/estrutura-organizacional
  - modulo/usuarios
  - modulo/arquivos
---

# Inventário de funcionalidades — Gestão de Cadastros, Acessos e Arquivos

## 1. Objetivo

Este inventário lista as funcionalidades de Estrutura Organizacional, Perfis e Permissões, Usuários e Arquivos, incluindo a busca, para a seleção do que entra na entrega de 23/10/2026. É o entregável da [TASK-DOC-032 — Definir as funcionalidades de Usuários, Estrutura Organizacional e Arquivos, incluindo a busca](../../09-tasks/documentacao/task-doc-032-definir-funcionalidades-de-usuarios-estrutura-e-arquivos.md).

O documento é preenchido por etapas, conforme as subtarefas da TASK-DOC-032 no ClickUp:

| Etapa | Conteúdo | Situação |
|---|---|---|
| 032.1 | Funcionalidades e módulo dono, seção 3 | Preenchida em 2026-10-02 |
| 032.2 | Recorte e cobertura, seção 3 | Cobertura preliminar; recorte a definir na seleção do MVP |
| 032.3 | Busca, seção 5 | A preencher |
| 032.4 | Conflitos entre fontes, seção 6 | Conflitos preliminares registrados |
| 032.5 | Feature Specs a criar, seção 7 | A preencher depois do recorte |
| 032.6 | Validação do recorte, seção 8 | A preencher |

## 2. Fontes e valores usados

**Fonte principal:** a lista de funcionalidades elaborada por Eduardo Kipper e Bianca Volpato e informada por Eduardo Kipper em 2026-10-02, citada nas tabelas como "Lista de 2026-10-02". Ela é organizada pelas telas de cada módulo e traz a busca dentro de cada entidade.

**Fontes complementares:** a [seção 13 do Mapa do Módulo — Gestão de Cadastros, Acessos e Arquivos](../../05-experiencia-do-usuario/sitemap/mapa-do-modulo-gestao-de-cadastros-acessos-e-arquivos.md#13-mapa-visual-simplificado) (status: em revisão; usado como contexto não validado), os ADRs aprovados e as Tasks existentes dos módulos.

**Módulo dono:** segue o [ADR-015 — Fotos pelo Serviço de Arquivos](../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md), o [ADR-016 — Mutações de colaboradores no Serviço de Usuários](../../02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md) e, para Perfis e Permissões, a solicitação de Eduardo Kipper de 2026-10-02 descrita na seção 3.2.

**Recorte:** `entrega de 23/10`, `posterior` ou `fora do produto`. Enquanto a seleção do MVP não for feita, a coluna mostra `a definir`.

**Cobertura:** `coberta por Task existente`, `precisa de Feature Spec` ou `depende de decisão`. A cobertura é preliminar: as Tasks existentes são de backend e tratam de decisões pontuais, e a coluna "Observação" diz o que cada uma cobre.

## 3. Funcionalidades por módulo

### 3.1 Estrutura Organizacional

#### Propriedades

| #   | Funcionalidade                                              | Módulo dono              | Fonte                                           | Recorte   | Cobertura                  | Task ou Feature Spec     | Observação                                                                                                                                    |
| --- | ----------------------------------------------------------- | ------------------------ | ----------------------------------------------- | --------- | -------------------------- | ------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | Cadastrar propriedade, com envio de foto                    | Estrutura Organizacional | Lista de 2026-10-02; Mapa, seção 13; ADR-015    | a definir | precisa de Feature Spec    | `TASK-ORG-001` (parcial) | A foto é enviada ao Serviço de Arquivos, e a propriedade guarda `photoFileId`, conforme o ADR-015. A TASK-ORG-001 cobre só o vínculo da foto. |
| 2   | Detalhar propriedade                                        | Estrutura Organizacional | Lista de 2026-10-02; Mapa, seção 13             | a definir | precisa de Feature Spec    | —                        |                                                                                                                                               |
| 3   | Editar propriedade                                          | Estrutura Organizacional | Lista de 2026-10-02; Mapa, seção 13             | a definir | precisa de Feature Spec    | `TASK-ORG-002` (parcial) | A TASK-ORG-002 cobre o controle otimista de concorrência.                                                                                     |
| 4   | Listar propriedades                                         | Estrutura Organizacional | Lista de 2026-10-02; Mapa, seção 13             | a definir | precisa de Feature Spec    | `TASK-ORG-005` (parcial) | A contagem de colaboradores vem do Serviço de Usuários, conforme o ADR-016, pela TASK-ORG-005 e pela TASK-USER-003.                           |
| 5   | Inativar propriedade                                        | Estrutura Organizacional | Lista de 2026-10-02; ADR-016                    | a definir | precisa de Feature Spec    | —                        | O ADR-016 cita a rota `POST /properties/{id}/inactivate`.                                                                                     |
| 6   | Vincular setores à propriedade e detalhar o setor vinculado | Estrutura Organizacional | Lista de 2026-10-02                             | a definir | coberta por Task existente | `TASK-ORG-002`           | A TASK-ORG-002 cobre a substituição atômica dos vínculos de setores no backend.                                                               |
| 7   | Transferir usuários                                         | Usuários                 | Lista de 2026-10-02; ADR-016                    | a definir | precisa de Feature Spec    | —                        | Aparece na tela da propriedade, mas a mutação é do Serviço de Usuários, em `POST /users/{id}/transfer`, conforme o ADR-016.                   |
| 8   | Inativar usuários a partir da propriedade                   | Usuários                 | Lista de 2026-10-02; ADR-016                    | a definir | coberta por Task existente | `TASK-USER-002`          | A lista o descreve como braço do módulo de Usuários. É a mesma operação da seção 3.3, item 7.                                                 |
| 9   | Histórico da propriedade                                    | Estrutura Organizacional | Lista de 2026-10-02                             | a definir | precisa de Feature Spec    | —                        | Ver conflito C7.                                                                                                                              |
| 10  | Buscar propriedades, com filtro                             | Estrutura Organizacional | Lista de 2026-10-02; Mapa, seção 13 (Consultas) | a definir | precisa de Feature Spec    | —                        | Detalhamento na seção 5.                                                                                                                      |

#### Setores

| # | Funcionalidade | Módulo dono | Fonte | Recorte | Cobertura | Task ou Feature Spec | Observação |
|---|---|---|---|---|---|---|---|
| 1 | Gerar relatório do setor | Estrutura Organizacional | Lista de 2026-10-02; ADR-018 | a definir | coberta por Task existente | `TASK-ORG-003` | Exportação CSV de `GET /sectors/report`, conforme o [ADR-018](../../02-arquitetura/adrs/ADR-018-exportacao-csv-direta-localizada.md). |
| 2 | Cadastrar setor | Estrutura Organizacional | Lista de 2026-10-02; Mapa, seção 13 | a definir | precisa de Feature Spec | — | |
| 3 | Detalhar setor | Estrutura Organizacional | Lista de 2026-10-02 | a definir | precisa de Feature Spec | `TASK-ORG-002` (parcial) | A TASK-ORG-002 cobre a presença derivada do setor. |
| 4 | Editar setor | Estrutura Organizacional | Lista de 2026-10-02; Mapa, seção 13 | a definir | precisa de Feature Spec | `TASK-ORG-002` (parcial) | A TASK-ORG-002 cobre o controle otimista de concorrência. |
| 5 | Listar setores | Estrutura Organizacional | Lista de 2026-10-02; Mapa, seção 13 | a definir | precisa de Feature Spec | — | |
| 6 | Vincular cargos ao setor e detalhar o cargo vinculado | Estrutura Organizacional | Lista de 2026-10-02 | a definir | precisa de Feature Spec | — | |
| 7 | Histórico do setor | Estrutura Organizacional | Lista de 2026-10-02 | a definir | precisa de Feature Spec | — | Ver conflito C7. |
| 8 | Buscar setores, com filtro | Estrutura Organizacional | Lista de 2026-10-02; Mapa, seção 13 (Consultas) | a definir | precisa de Feature Spec | — | Detalhamento na seção 5. |

#### Cargos

| # | Funcionalidade | Módulo dono | Fonte | Recorte | Cobertura | Task ou Feature Spec | Observação |
|---|---|---|---|---|---|---|---|
| 1 | Listar cargos | Estrutura Organizacional | Lista de 2026-10-02; Mapa, seção 13; ADR-020 | a definir | coberta por Task existente | `TASK-ORG-004` | Catálogo em `/job-titles`, conforme o [ADR-020](../../02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md). |
| 2 | Cadastrar cargo | Estrutura Organizacional | Lista de 2026-10-02; Mapa, seção 13; ADR-020 | a definir | coberta por Task existente | `TASK-ORG-004` | |
| 3 | Detalhar cargo | Estrutura Organizacional | Lista de 2026-10-02; ADR-020 | a definir | coberta por Task existente | `TASK-ORG-004` | |
| 4 | Editar cargo | Estrutura Organizacional | Lista de 2026-10-02; Mapa, seção 13; ADR-020 | a definir | coberta por Task existente | `TASK-ORG-004` | |
| 5 | Inativar cargo | Estrutura Organizacional | Lista de 2026-10-02; ADR-020 | a definir | coberta por Task existente | `TASK-ORG-004` | |
| 6 | Histórico do cargo | Estrutura Organizacional | Lista de 2026-10-02 | a definir | precisa de Feature Spec | — | Ver conflito C7. |
| 7 | Visualizar colaboradores do cargo | Estrutura Organizacional | Lista de 2026-10-02; ADR-016 | a definir | precisa de Feature Spec | — | Os colaboradores são dados do Serviço de Usuários, consultados conforme o ADR-016. A TASK-USER-003 expõe vínculos por propriedade, não por cargo. |
| 8 | Buscar cargos, com filtro | Estrutura Organizacional | Lista de 2026-10-02; Mapa, seção 13 (Consultas) | a definir | coberta por Task existente | `TASK-ORG-004` (parcial) | A TASK-ORG-004 cobre a busca por trecho do nome. Os filtros ficam na seção 5. |

### 3.2 Perfis e Permissões

Em 2026-10-02, Eduardo Kipper decidiu que Perfis e Permissões é um braço do módulo de Usuários, responsável apenas pelo perfil e pelos vínculos do perfil; que cada módulo cria no sistema as próprias permissões, que são apenas vinculadas aos perfis; e que não há limite de perfis. Essa decisão contraria o [ADR-007 — Modelo de autorização](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md) e o [ADR-013 — Identidade e papéis na autenticação](../../02-arquitetura/adrs/ADR-013-identidade-e-papeis-na-autenticacao.md) aprovados, e as novas versões desses ADRs aguardam aprovação. Ver conflito C1.

| # | Funcionalidade | Módulo dono | Fonte | Recorte | Cobertura | Task ou Feature Spec | Observação |
|---|---|---|---|---|---|---|---|
| 1 | Criar perfil | Usuários | Lista de 2026-10-02; Mapa, seção 13 | a definir | precisa de Feature Spec | — | O perfil `admin` existe desde a instalação, conforme a solicitação de 2026-10-02. |
| 2 | Listar perfis | Usuários | Lista de 2026-10-02; Mapa, seção 13 | a definir | precisa de Feature Spec | — | |
| 3 | Detalhar perfil e listar as permissões dele | Usuários | Lista de 2026-10-02; Mapa, seção 13 | a definir | precisa de Feature Spec | — | |
| 4 | Vincular permissões ao perfil | Usuários | Lista de 2026-10-02; Mapa, seção 13 | a definir | precisa de Feature Spec | — | Só vincula permissões registradas pelos módulos. O escopo de cada vínculo usa os valores do ADR-007. |
| 5 | Buscar perfis | Usuários | Lista de 2026-10-02; Mapa, seção 13 (Consultas) | a definir | precisa de Feature Spec | — | Detalhamento na seção 5. |
| 6 | Histórico do perfil | Usuários | Lista de 2026-10-02; Mapa, seção 13 | a definir | precisa de Feature Spec | — | Ver conflito C7. |

Capacidades técnicas que decorrem da decisão de 2026-10-02 e não são telas: o registro, por cada serviço, do catálogo das próprias permissões, e a consulta de perfis e permissões pela Auth API. São trabalho de Task de backend, não de Feature Spec, e substituem a [TASK-ORG-007](../../09-tasks/backend/task-org-007-expor-papeis-e-permissoes-a-auth-api.md), que atribui essa consulta a Estrutura Organizacional.

### 3.3 Usuários

| # | Funcionalidade | Módulo dono | Fonte | Recorte | Cobertura | Task ou Feature Spec | Observação |
|---|---|---|---|---|---|---|---|
| 1 | Fazer o pré-cadastro, com telefone e e-mail | Usuários | Lista de 2026-10-02; Mapa, seção 13 | a definir | depende de decisão | — | O Mapa prevê pré-cadastro, aprovação pelo RH e cadastro efetivo. A lista não traz a aprovação. Ver conflito C2. |
| 2 | Buscar usuários | Usuários | Lista de 2026-10-02; Mapa, seção 13 (Consultas) | a definir | precisa de Feature Spec | — | Detalhamento na seção 5. |
| 3 | Cadastrar usuário, com envio de documentos | Usuários | Lista de 2026-10-02; Mapa, seção 13 | a definir | depende de decisão | — | Os documentos vão ao Serviço de Arquivos. Tipos, tamanhos e retenção de documentos estão em aberto no `INV-001` do [Inventário de anotações da TASK-DOC-027](../../09-tasks/documentacao/inventario-task-doc-027.md). |
| 4 | Enviar link de acesso, com o login temporário e o download do aplicativo | PENDENTE | Lista de 2026-10-02 | a definir | depende de decisão | — | A credencial é gravada só pela Auth API, conforme o [ADR-025](../../02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md), mas o envio parte do cadastro de usuário. Falta definir o dono e o canal de envio. |
| 5 | Listar usuários | Usuários | Lista de 2026-10-02; Mapa, seção 13 | a definir | precisa de Feature Spec | — | |
| 6 | Detalhar usuário | Usuários | Lista de 2026-10-02; Mapa, seção 13 | a definir | precisa de Feature Spec | — | |
| 7 | Inativar usuário, com motivo e bloqueio por lista restritiva conforme o motivo | Usuários | Lista de 2026-10-02; Mapa, seção 13; ADR-016 | a definir | depende de decisão | `TASK-USER-002` (parcial) | A TASK-USER-002 cobre a inativação com revogação imediata. Motivo e lista restritiva não têm regra. Ver conflito C6. |
| 8 | Editar dados do usuário | Usuários | Lista de 2026-10-02; Mapa, seção 13 | a definir | precisa de Feature Spec | — | |
| 9 | Vincular perfil ao usuário | Usuários | Lista de 2026-10-02; Mapa, seção 13 ("Definir perfil de acesso") | a definir | precisa de Feature Spec | — | Vínculo do braço de Perfis e Permissões, conforme a seção 3.2. |
| 10 | Histórico do usuário | Usuários | Lista de 2026-10-02; Mapa, seção 13 | a definir | precisa de Feature Spec | — | Ver conflito C7. |

### 3.4 Arquivos

| # | Funcionalidade | Módulo dono | Fonte | Recorte | Cobertura | Task ou Feature Spec | Observação |
|---|---|---|---|---|---|---|---|
| 1 | Buscar arquivos, com filtro | Arquivos | Lista de 2026-10-02; Mapa, seção 13 (Consultas) | a definir | precisa de Feature Spec | — | Detalhamento na seção 5. |
| 2 | Anexar arquivo, com detalhes | Arquivos | Lista de 2026-10-02; Mapa, seção 13 | a definir | depende de decisão | `TASK-ARQ-001`, `TASK-ARQ-002` (parcial) | As Tasks cobrem o envio em duas etapas e a verificação de conteúdo. Os tipos aceitos além de fotos dependem do `INV-001`. |
| 3 | Pré-visualizar arquivo | Arquivos | Lista de 2026-10-02; Mapa, seção 13 | a definir | precisa de Feature Spec | `TASK-ARQ-001` (parcial) | A TASK-ARQ-001 cobre a URL assinada de leitura. |
| 4 | Excluir arquivo | Arquivos | Lista de 2026-10-02 | a definir | depende de decisão | — | A retenção está em aberto no `INV-001`. |
| 5 | Alterar arquivo | Arquivos | Lista de 2026-10-02; Mapa, seção 13 ("Substituir arquivo") | a definir | precisa de Feature Spec | — | **PENDENTE:** definir se "alterar" é editar os detalhes, substituir o arquivo ou ambos. |
| 6 | Histórico do arquivo | Arquivos | Lista de 2026-10-02; Mapa, seção 13 | a definir | precisa de Feature Spec | — | Ver conflito C7. |
| 7 | Etiquetar arquivos | Arquivos | Lista de 2026-10-02 | a definir | precisa de Feature Spec | — | Ver conflito C5. |
| 8 | Organizar arquivos em pastas | Arquivos | Lista de 2026-10-02 | a definir | precisa de Feature Spec | — | |
| 9 | Definir permissões de visualização de pastas e arquivos | Arquivos | Lista de 2026-10-02; Mapa, seção 13; ADR-003 | a definir | depende de decisão | — | O [ADR-003](../../02-arquitetura/adrs/ADR-003-armazenamento-de-arquivos-no-amazon-s3.md) atribui ao Serviço de Arquivos a autorização. Ver conflito C4. |
| 10 | Mover, copiar e colar arquivos | Arquivos | Lista de 2026-10-02 | a definir | precisa de Feature Spec | — | |

### 3.5 Consultas

A lista de 2026-10-02 trata a busca dentro de cada entidade: propriedades, setores, cargos, perfis, usuários e arquivos. As consultas da seção 13 do Mapa correspondem a esses itens, exceto a consulta de pré-cadastros, registrada na seção 4. O detalhamento da busca, e a definição entre busca por módulo e consulta global, ficam na seção 5.

## 4. Itens do Mapa do Módulo sem correspondência na lista

Os itens abaixo estão na seção 13 do Mapa do Módulo e não aparecem na lista de 2026-10-02. Cada um precisa ser incluído no inventário ou registrado como descartado, com o motivo.

| Área do Mapa | Item | Correspondência provável | Decisão |
|---|---|---|---|
| Usuários — Pré-cadastros | Salvar rascunho | — | PENDENTE |
| Usuários — Pré-cadastros | Enviar para análise | — | PENDENTE |
| Usuários — Pré-cadastros | Corrigir pré-cadastro devolvido | — | PENDENTE |
| Usuários — Pré-cadastros | Reenviar para análise | — | PENDENTE |
| Usuários — Pré-cadastros | Visualizar histórico do pré-cadastro | Histórico do usuário, seção 3.3, item 10 | PENDENTE |
| Usuários — Aprovação RH | Visualizar pré-cadastros pendentes, conferir dados, aprovar, devolver, reprovar e registrar decisão | — | PENDENTE |
| Usuários — Cadastro efetivo | Gerar cadastro após aprovação | Cadastro de usuário, seção 3.3, item 3 | PENDENTE |
| Usuários — Cadastro efetivo | Complementar dados do usuário | Cadastro de usuário, seção 3.3, item 3 | PENDENTE |
| Usuários — Cadastro efetivo | Vincular propriedade, setor e cargo | Cadastro de usuário, seção 3.3, item 3 | PENDENTE |
| Usuários — Cadastro efetivo | Vincular gestor | — | PENDENTE. O gestor é derivado, e não cadastrado; ver conflito C3 |
| Usuários — Cadastro efetivo | Ativar usuário | Link de acesso, seção 3.3, item 4 | PENDENTE |
| Usuários | Visualizar arquivos do usuário | — | PENDENTE |
| Estrutura Organizacional — Hierarquia | Visualizar estrutura, vínculos e gestores | — | PENDENTE. A hierarquia está incompleta na seção 23.1 das Regras de negócio de Estrutura Organizacional |
| Perfis e Permissões | Editar perfil | Vincular permissões ao perfil, seção 3.2, item 4 | PENDENTE. Falta definir se nome e descrição do perfil são editáveis |
| Perfis e Permissões | Matriz de permissões | — | PENDENTE |
| Perfis e Permissões | Usuários vinculados ao perfil | — | PENDENTE |
| Arquivos | Arquivos por pré-cadastro | — | PENDENTE |
| Arquivos | Arquivos por usuário | — | PENDENTE |
| Arquivos | Categorizar arquivo | Etiquetar arquivos, seção 3.4, item 7 | PENDENTE |
| Arquivos | Vincular arquivo a pré-cadastro, usuário, propriedade ou setor | — | PENDENTE |
| Arquivos | Baixar arquivo | — | PENDENTE |
| Consultas | Consultar pré-cadastros | — | PENDENTE |

## 5. Busca

> **PENDENTE:** preencher na etapa 032.3, para Estrutura Organizacional, Usuários e Arquivos, as entidades pesquisáveis, os campos de busca, os filtros, a ordenação, a paginação e a permissão e o escopo que limitam o resultado.

> **PENDENTE:** definir se a busca é feita dentro de cada módulo ou se existe uma consulta global entre módulos, como prevê a área Consultas do Mapa do Módulo. Pelo [ADR-001 — Persistência por microsserviço](../../02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md), cada serviço tem banco próprio, e uma consulta global exigiria agregação entre serviços ou índice compartilhado. A lista de 2026-10-02 posiciona a busca dentro de cada entidade.

## 6. Conflitos entre fontes

Conflitos identificados no levantamento. A etapa 032.4 completa esta lista.

| # | Conflito | Fontes envolvidas |
|---|---|---|
| C1 | Dono de perfil e permissão. O ADR-007 aprovado atribui papel, permissão e vínculos de acesso a Estrutura Organizacional, e o ADR-013 aprovado fixa sete códigos de papel. A decisão de 2026-10-02 atribui perfis ao módulo de Usuários, sem limite de quantidade, com permissões criadas por cada módulo. As novas versões dos ADRs aguardam aprovação, e a TASK-ORG-007 e a TASK-DOC-031 precisam ser revistas. | ADR-007; ADR-013; TASK-ORG-007; TASK-DOC-031; Lista de 2026-10-02 |
| C2 | Etapas do cadastro de usuário. O Mapa prevê pré-cadastro pelo gerente, aprovação pelo RH e cadastro efetivo. A lista traz pré-cadastro com telefone e e-mail, cadastro com documentos e link de acesso, sem aprovação pelo RH. | Mapa, seções 6.5, 11 e 13; Lista de 2026-10-02 |
| C3 | Múltiplos vínculos e gestor derivado. O Mapa prevê "Vincular gestor" como ação do cadastro efetivo. A seção 23.4 das [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md#234-revisão-dos-casos-de-uso-originais-após-as-decisões-de-negócio) define um único vínculo oficial Propriedade + Setor + Cargo e um gestor derivado do responsável principal, e não cadastrado manualmente. | Mapa, seções 6.1, 11.3 e 13; Regras de negócio de Estrutura Organizacional, seção 23.4 (em revisão) |
| C4 | Cargo e perfil. A seção 4 do Mapa prevê "controlar permissões por perfil, cargo ou necessidade de uso". O ADR-020 reserva `role` ao perfil de autorização e usa `jobTitle` para cargo, e o ADR-007 concede permissões apenas por perfil. As permissões por pasta e arquivo da seção 3.4, item 9, também precisam ser compatibilizadas com esse modelo. | Mapa, seção 4; ADR-007; ADR-020; Lista de 2026-10-02 |
| C5 | Categorias e etiquetas de arquivo. O Mapa prevê categorias fixas, como documento pessoal e contrato. A lista traz etiquetas e pastas. | Mapa, seção 6.3; Lista de 2026-10-02 |
| C6 | Situações do usuário. O Mapa prevê Ativo, Pendente, Inativo e Bloqueado. A lista acrescenta motivo de inativação e lista restritiva, que não aparecem em nenhuma fonte. A seção 23.3 das Regras de negócio de Estrutura Organizacional deixa em aberto o efeito de Bloqueado. | Mapa, seção 8; Regras de negócio de Estrutura Organizacional, seção 23.3 (em revisão); Lista de 2026-10-02 |
| C7 | Histórico. A lista traz histórico em todas as entidades, e o [ADR-008 — Retenção e integridade da auditoria](../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md) define a auditoria. Falta definir se o histórico exibido na tela é a consulta à auditoria ou um registro próprio de cada módulo. | ADR-008; Lista de 2026-10-02 |

## 7. Feature Specs a criar

> **PENDENTE:** preencher na etapa 032.5, depois da seleção do MVP, com identificador proposto, título e módulo de cada funcionalidade com recorte `entrega de 23/10` e cobertura `precisa de Feature Spec`.

## 8. Validação do recorte

> **PENDENTE:** registrar o nome do solicitante e a data em que o recorte foi validado.

## 9. Pendências

> **PENDENTE:** selecionar o recorte de cada funcionalidade da seção 3, com Eduardo Kipper e Bianca Volpato.

> **PENDENTE:** decidir a inclusão ou o descarte, com motivo, de cada item da seção 4.

> **PENDENTE:** definir o módulo dono e o canal de envio do link de acesso, da seção 3.3, item 4. A entrega de 23/10 é no ambiente local, e um envio externo, por e-mail ou mensagem, precisaria de mock.

> **PENDENTE:** as principais fontes complementares estão `em-revisao`. Cada funcionalidade do recorte de 23/10 precisa de validação humana antes de virar Feature Spec.

## Referências

- [TASK-DOC-032 — Definir as funcionalidades de Usuários, Estrutura Organizacional e Arquivos, incluindo a busca](../../09-tasks/documentacao/task-doc-032-definir-funcionalidades-de-usuarios-estrutura-e-arquivos.md);
- [Mapa do Módulo — Gestão de Cadastros, Acessos e Arquivos](../../05-experiencia-do-usuario/sitemap/mapa-do-modulo-gestao-de-cadastros-acessos-e-arquivos.md) (status: em revisão);
- [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md) (status: em revisão);
- [ADR-001 — Persistência por microsserviço](../../02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md);
- [ADR-003 — Armazenamento de arquivos no Amazon S3](../../02-arquitetura/adrs/ADR-003-armazenamento-de-arquivos-no-amazon-s3.md);
- [ADR-007 — Modelo de autorização](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md);
- [ADR-008 — Retenção e integridade da auditoria](../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md);
- [ADR-013 — Identidade e papéis na autenticação](../../02-arquitetura/adrs/ADR-013-identidade-e-papeis-na-autenticacao.md);
- [ADR-015 — Fotos pelo Serviço de Arquivos](../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md);
- [ADR-016 — Mutações de colaboradores no Serviço de Usuários](../../02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md);
- [ADR-018 — Exportação CSV direta e localizada](../../02-arquitetura/adrs/ADR-018-exportacao-csv-direta-localizada.md);
- [ADR-020 — Catálogo de cargos em rota própria](../../02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md);
- [ADR-025 — Dados de usuário na autenticação](../../02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md);
- [Inventário de anotações da TASK-DOC-027](../../09-tasks/documentacao/inventario-task-doc-027.md);
- `TASK-ORG-001` a `TASK-ORG-007`, `TASK-USER-001` a `TASK-USER-003`, `TASK-ARQ-001` e `TASK-ARQ-002`, em [Tasks do SURA](../../09-tasks/README.md).
