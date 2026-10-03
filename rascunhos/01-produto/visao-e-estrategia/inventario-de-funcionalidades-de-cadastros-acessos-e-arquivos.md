---
tipo: produto
status: rascunho
modulo:
  - estrutura-organizacional
  - usuarios
  - arquivos
area: produto
atualizado_em: 2026-10-03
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
| 032.2 | Recorte e cobertura, seção 3 | Recorte selecionado em 2026-10-02, aguardando validação; cobertura preliminar |
| 032.3 | Busca, seção 5 | A preencher |
| 032.4 | Conflitos entre fontes, seção 6 | Conflitos preliminares registrados |
| 032.5 | Feature Specs a criar, seção 7 | Rascunhadas em 2026-10-02 para todas as funcionalidades, antes do recorte |
| 032.6 | Validação do recorte, seção 8 | A preencher |

## 2. Fontes e valores usados

**Fonte principal:** a lista de funcionalidades elaborada por Eduardo Kipper e Bianca Volpato e informada por Eduardo Kipper em 2026-10-02, citada nas tabelas como "Lista de 2026-10-02". Ela é organizada pelas telas de cada módulo e traz a busca dentro de cada entidade.

**Fontes complementares:** a [seção 13 do Mapa do Módulo — Gestão de Cadastros, Acessos e Arquivos](../../05-experiencia-do-usuario/sitemap/mapa-do-modulo-gestao-de-cadastros-acessos-e-arquivos.md#13-mapa-visual-simplificado) (status: em revisão; usado como contexto não validado), os ADRs aprovados e as Tasks existentes dos módulos.

**Módulo dono:** segue o [ADR-015 — Fotos pelo Serviço de Arquivos](../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md), o [ADR-016 — Mutações de colaboradores no Serviço de Usuários](../../02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md) e, para Perfis e Permissões, a solicitação de Eduardo Kipper de 2026-10-02 descrita na seção 3.2.

**Recorte:** `entrega de 23/10`, `posterior` ou `fora do produto`. A seleção do MVP foi feita por Bianca Volpato em 2026-10-02 e ainda depende da validação do solicitante, registrada na seção 8.

**Cobertura:** `coberta por Task existente`, `precisa de Feature Spec` ou `depende de decisão`. A cobertura é preliminar: as Tasks existentes são de backend e tratam de decisões pontuais, e a coluna "Observação" diz o que cada uma cobre.

## 3. Funcionalidades por módulo

### 3.1 Estrutura Organizacional

#### Propriedades

| # | Funcionalidade | Módulo dono | Fonte | Recorte | Cobertura | Task ou Feature Spec | Observação |
|---|---|---|---|---|---|---|---|
| 1 | Cadastrar propriedade, com envio de foto | Estrutura Organizacional | Lista de 2026-10-02; Mapa, seção 13; ADR-015 | entrega de 23/10 | precisa de Feature Spec | `TASK-ORG-001` (parcial); `FEAT-ORG-001` | A foto é enviada ao Serviço de Arquivos, e a propriedade guarda `photoFileId`, conforme o ADR-015. A TASK-ORG-001 cobre só o vínculo da foto. |
| 2 | Detalhar propriedade | Estrutura Organizacional | Lista de 2026-10-02; Mapa, seção 13 | entrega de 23/10 | precisa de Feature Spec | `FEAT-ORG-001` | |
| 3 | Editar propriedade | Estrutura Organizacional | Lista de 2026-10-02; Mapa, seção 13 | entrega de 23/10 | precisa de Feature Spec | `TASK-ORG-002` (parcial); `FEAT-ORG-001` | A TASK-ORG-002 cobre o controle otimista de concorrência. |
| 4 | Listar propriedades | Estrutura Organizacional | Lista de 2026-10-02; Mapa, seção 13 | entrega de 23/10 | precisa de Feature Spec | `TASK-ORG-005` (parcial); `FEAT-ORG-001` | A contagem de colaboradores vem do Serviço de Usuários, conforme o ADR-016, pela TASK-ORG-005 e pela TASK-USER-003. |
| 5 | Inativar propriedade | Estrutura Organizacional | Lista de 2026-10-02; ADR-016 | entrega de 23/10 | precisa de Feature Spec | `FEAT-ORG-001` | O ADR-016 cita a rota `POST /properties/{id}/inactivate`. |
| 6 | Vincular setores à propriedade e detalhar o setor vinculado | Estrutura Organizacional | Lista de 2026-10-02 | entrega de 23/10 | coberta por Task existente | `TASK-ORG-002`; `FEAT-ORG-002` | A TASK-ORG-002 cobre a substituição atômica dos vínculos de setores no backend. |
| 7 | Transferir usuários | Usuários | Lista de 2026-10-02; ADR-016 | posterior | precisa de Feature Spec | `FEAT-USER-005` | Aparece na tela da propriedade, mas a mutação é do Serviço de Usuários, em `POST /users/{id}/transfer`, conforme o ADR-016. |
| 8 | Inativar usuários a partir da propriedade | Usuários | Lista de 2026-10-02; ADR-016 | posterior | coberta por Task existente | `TASK-USER-002`; `FEAT-USER-006` | A lista o descreve como braço do módulo de Usuários. É a mesma operação da seção 3.3, item 7. |
| 9 | Histórico da propriedade | Estrutura Organizacional | Lista de 2026-10-02 | posterior | precisa de Feature Spec | `FEAT-ORG-006` | Ver conflito C7. |
| 10 | Buscar propriedades, com filtro | Estrutura Organizacional | Lista de 2026-10-02; Mapa, seção 13 (Consultas) | entrega de 23/10 | precisa de Feature Spec | `FEAT-ORG-007` | Detalhamento na seção 5. |

#### Setores

| # | Funcionalidade | Módulo dono | Fonte | Recorte | Cobertura | Task ou Feature Spec | Observação |
|---|---|---|---|---|---|---|---|
| 1 | Gerar relatório do setor | Estrutura Organizacional | Lista de 2026-10-02; ADR-018 | entrega de 23/10 | coberta por Task existente | `TASK-ORG-003`; `FEAT-ORG-003` | Exportação CSV de `GET /sectors/report`, conforme o [ADR-018](../../02-arquitetura/adrs/ADR-018-exportacao-csv-direta-localizada.md). |
| 2 | Cadastrar setor | Estrutura Organizacional | Lista de 2026-10-02; Mapa, seção 13 | entrega de 23/10 | precisa de Feature Spec | `FEAT-ORG-003` | |
| 3 | Detalhar setor | Estrutura Organizacional | Lista de 2026-10-02 | entrega de 23/10 | precisa de Feature Spec | `TASK-ORG-002` (parcial); `FEAT-ORG-003` | A TASK-ORG-002 cobre a presença derivada do setor. |
| 4 | Editar setor | Estrutura Organizacional | Lista de 2026-10-02; Mapa, seção 13 | entrega de 23/10 | precisa de Feature Spec | `TASK-ORG-002` (parcial); `FEAT-ORG-003` | A TASK-ORG-002 cobre o controle otimista de concorrência. |
| 5 | Listar setores | Estrutura Organizacional | Lista de 2026-10-02; Mapa, seção 13 | entrega de 23/10 | precisa de Feature Spec | `FEAT-ORG-003` | |
| 6 | Vincular cargos ao setor e detalhar o cargo vinculado | Estrutura Organizacional | Lista de 2026-10-02 | entrega de 23/10 | precisa de Feature Spec | `FEAT-ORG-004` | |
| 7 | Histórico do setor | Estrutura Organizacional | Lista de 2026-10-02 | posterior | precisa de Feature Spec | `FEAT-ORG-006` | Ver conflito C7. |
| 8 | Buscar setores, com filtro | Estrutura Organizacional | Lista de 2026-10-02; Mapa, seção 13 (Consultas) | entrega de 23/10 | precisa de Feature Spec | `FEAT-ORG-007` | Detalhamento na seção 5. |

#### Cargos

| # | Funcionalidade | Módulo dono | Fonte | Recorte | Cobertura | Task ou Feature Spec | Observação |
|---|---|---|---|---|---|---|---|
| 1 | Listar cargos | Estrutura Organizacional | Lista de 2026-10-02; Mapa, seção 13; ADR-020 | entrega de 23/10 | coberta por Task existente | `TASK-ORG-004`; `FEAT-ORG-005` | Catálogo em `/job-titles`, conforme o [ADR-020](../../02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md). |
| 2 | Cadastrar cargo | Estrutura Organizacional | Lista de 2026-10-02; Mapa, seção 13; ADR-020 | entrega de 23/10 | coberta por Task existente | `TASK-ORG-004`; `FEAT-ORG-005` | |
| 3 | Detalhar cargo | Estrutura Organizacional | Lista de 2026-10-02; ADR-020 | entrega de 23/10 | coberta por Task existente | `TASK-ORG-004`; `FEAT-ORG-005` | |
| 4 | Editar cargo | Estrutura Organizacional | Lista de 2026-10-02; Mapa, seção 13; ADR-020 | entrega de 23/10 | coberta por Task existente | `TASK-ORG-004`; `FEAT-ORG-005` | |
| 5 | Inativar cargo | Estrutura Organizacional | Lista de 2026-10-02; ADR-020 | entrega de 23/10 | coberta por Task existente | `TASK-ORG-004`; `FEAT-ORG-005` | |
| 6 | Histórico do cargo | Estrutura Organizacional | Lista de 2026-10-02 | posterior | precisa de Feature Spec | `FEAT-ORG-006` | Ver conflito C7. |
| 7 | Visualizar colaboradores do cargo | Estrutura Organizacional | Lista de 2026-10-02; ADR-016 | posterior | precisa de Feature Spec | `FEAT-ORG-005` | Os colaboradores são dados do Serviço de Usuários, consultados conforme o ADR-016. A TASK-USER-003 expõe vínculos por propriedade, não por cargo. |
| 8 | Buscar cargos, com filtro | Estrutura Organizacional | Lista de 2026-10-02; Mapa, seção 13 (Consultas) | entrega de 23/10 | coberta por Task existente | `TASK-ORG-004` (parcial); `FEAT-ORG-007` | A TASK-ORG-004 cobre a busca por trecho do nome. Os filtros ficam na seção 5. |

### 3.2 Perfis e Permissões

Em 2026-10-02, Eduardo Kipper decidiu que Perfis e Permissões é um braço do módulo de Usuários, responsável apenas pelo perfil e pelos vínculos do perfil; que cada módulo cria no sistema as próprias permissões, que são apenas vinculadas aos perfis; e que não há limite de perfis. Essa decisão contraria o [ADR-007 — Modelo de autorização](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md) e o [ADR-013 — Identidade e papéis na autenticação](../../02-arquitetura/adrs/ADR-013-identidade-e-papeis-na-autenticacao.md) aprovados, e as novas versões desses ADRs aguardam aprovação. Ver conflito C1.

No recorte de 2026-10-02, a entrega de 23/10 tem somente o perfil `admin`, com todas as permissões liberadas. A criação e a gestão dos demais perfis, itens 1 a 6 abaixo, ficam para depois de 23/10.

| # | Funcionalidade | Módulo dono | Fonte | Recorte | Cobertura | Task ou Feature Spec | Observação |
|---|---|---|---|---|---|---|---|
| 1 | Criar perfil | Usuários | Lista de 2026-10-02; Mapa, seção 13 | posterior | precisa de Feature Spec | `FEAT-USER-009` | O perfil `admin` existe desde a instalação, conforme a solicitação de 2026-10-02. |
| 2 | Listar perfis | Usuários | Lista de 2026-10-02; Mapa, seção 13 | posterior | precisa de Feature Spec | `FEAT-USER-009` | |
| 3 | Detalhar perfil e listar as permissões dele | Usuários | Lista de 2026-10-02; Mapa, seção 13 | posterior | precisa de Feature Spec | `FEAT-USER-009` | |
| 4 | Vincular permissões ao perfil | Usuários | Lista de 2026-10-02; Mapa, seção 13 | posterior | precisa de Feature Spec | `FEAT-USER-010` | Só vincula permissões registradas pelos módulos. O escopo de cada vínculo usa os valores do ADR-007. |
| 5 | Buscar perfis | Usuários | Lista de 2026-10-02; Mapa, seção 13 (Consultas) | posterior | precisa de Feature Spec | `FEAT-USER-008` | Detalhamento na seção 5. |
| 6 | Histórico do perfil | Usuários | Lista de 2026-10-02; Mapa, seção 13 | posterior | precisa de Feature Spec | `FEAT-USER-007` | Ver conflito C7. |

Capacidades técnicas que decorrem da decisão de 2026-10-02 e não são telas: o registro, por cada serviço, do catálogo das próprias permissões, e a consulta de perfis e permissões pela Auth API. São trabalho de Task de backend, não de Feature Spec, e substituem a [TASK-ORG-007](../../09-tasks/backend/task-org-007-expor-papeis-e-permissoes-a-auth-api.md), que atribui essa consulta a Estrutura Organizacional.

### 3.3 Usuários

| # | Funcionalidade | Módulo dono | Fonte | Recorte | Cobertura | Task ou Feature Spec | Observação |
|---|---|---|---|---|---|---|---|
| 1 | Fazer o pré-cadastro, com nome, breve descrição da pessoa, telefone, e-mail e CPF opcional | Usuários | Lista de 2026-10-02; Mapa, seção 13 | posterior | depende de decisão | `FEAT-USER-001` | Nome, breve descrição e CPF opcional foram definidos por Eduardo Kipper em 2026-10-02. Em 2026-10-03, Eduardo Kipper definiu o fluxo: o gerente envia o pré-cadastro, e o RH o analisa, solicita os dados ao candidato e faz o cadastro, sem aprovação. Ver conflito C2. |
| 2 | Buscar usuários | Usuários | Lista de 2026-10-02; Mapa, seção 13 (Consultas) | entrega de 23/10 | precisa de Feature Spec | `FEAT-USER-008` | Detalhamento na seção 5. |
| 3 | Cadastrar usuário, com envio de documentos | Usuários | Lista de 2026-10-02; Mapa, seção 13 | entrega de 23/10 | depende de decisão | `FEAT-USER-002` | Os documentos vão ao Serviço de Arquivos. Tipos, tamanhos e retenção de documentos estão em aberto no `INV-001` do [Inventário de anotações da TASK-DOC-027](../../09-tasks/documentacao/inventario-task-doc-027.md). |
| 4 | Enviar link de acesso, com o login temporário e o download do aplicativo | PENDENTE | Lista de 2026-10-02 | posterior | depende de decisão | `FEAT-USER-003` | A credencial é gravada só pela Auth API, conforme o [ADR-025](../../02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md), mas o envio parte do cadastro de usuário. Falta definir o dono e o canal de envio. |
| 5 | Listar usuários | Usuários | Lista de 2026-10-02; Mapa, seção 13 | entrega de 23/10 | precisa de Feature Spec | `FEAT-USER-004` | |
| 6 | Detalhar usuário | Usuários | Lista de 2026-10-02; Mapa, seção 13 | entrega de 23/10 | precisa de Feature Spec | `FEAT-USER-004` | |
| 7 | Inativar usuário, com motivo e bloqueio por lista restritiva conforme o motivo | Usuários | Lista de 2026-10-02; Mapa, seção 13; ADR-016 | entrega de 23/10 | depende de decisão | `TASK-USER-002` (parcial); `FEAT-USER-006` | A TASK-USER-002 cobre a inativação com revogação imediata. Motivo e lista restritiva não têm regra. Ver conflito C6. |
| 8 | Editar dados do usuário | Usuários | Lista de 2026-10-02; Mapa, seção 13 | posterior | precisa de Feature Spec | `FEAT-USER-004` | |
| 9 | Vincular perfil ao usuário | Usuários | Lista de 2026-10-02; Mapa, seção 13 ("Definir perfil de acesso") | posterior | precisa de Feature Spec | `FEAT-USER-011` | Vínculo do braço de Perfis e Permissões, conforme a seção 3.2. |
| 10 | Histórico do usuário | Usuários | Lista de 2026-10-02; Mapa, seção 13 | posterior | precisa de Feature Spec | `FEAT-USER-007` | Ver conflito C7. |

### 3.4 Arquivos

| # | Funcionalidade | Módulo dono | Fonte | Recorte | Cobertura | Task ou Feature Spec | Observação |
|---|---|---|---|---|---|---|---|
| 1 | Buscar arquivos, com filtro | Arquivos | Lista de 2026-10-02; Mapa, seção 13 (Consultas) | entrega de 23/10 | precisa de Feature Spec | `FEAT-ARQ-007` | Detalhamento na seção 5. |
| 2 | Anexar arquivo, com detalhes | Arquivos | Lista de 2026-10-02; Mapa, seção 13 | entrega de 23/10 | depende de decisão | `TASK-ARQ-001`, `TASK-ARQ-002` (parcial); `FEAT-ARQ-001` | As Tasks cobrem o envio em duas etapas e a verificação de conteúdo. Os tipos aceitos além de fotos dependem do `INV-001`. |
| 3 | Pré-visualizar arquivo | Arquivos | Lista de 2026-10-02; Mapa, seção 13 | entrega de 23/10 | precisa de Feature Spec | `TASK-ARQ-001` (parcial); `FEAT-ARQ-002` | A TASK-ARQ-001 cobre a URL assinada de leitura. |
| 4 | Excluir arquivo | Arquivos | Lista de 2026-10-02 | posterior | depende de decisão | `FEAT-ARQ-003` | A retenção está em aberto no `INV-001`. |
| 5 | Alterar arquivo | Arquivos | Lista de 2026-10-02; Mapa, seção 13 ("Substituir arquivo") | posterior | precisa de Feature Spec | `FEAT-ARQ-003` | **PENDENTE:** definir se "alterar" é editar os detalhes, substituir o arquivo ou ambos. |
| 6 | Histórico do arquivo | Arquivos | Lista de 2026-10-02; Mapa, seção 13 | posterior | precisa de Feature Spec | `FEAT-ARQ-006` | Ver conflito C7. |
| 7 | Etiquetar arquivos | Arquivos | Lista de 2026-10-02 | posterior | precisa de Feature Spec | `FEAT-ARQ-004` | Ver conflito C5. |
| 8 | Organizar arquivos em pastas | Arquivos | Lista de 2026-10-02 | posterior | precisa de Feature Spec | `FEAT-ARQ-004` | |
| 9 | Definir permissões de visualização de pastas e arquivos | Arquivos | Lista de 2026-10-02; Mapa, seção 13; ADR-003 | posterior | depende de decisão | `FEAT-ARQ-005` | O [ADR-003](../../02-arquitetura/adrs/ADR-003-armazenamento-de-arquivos-no-amazon-s3.md) atribui ao Serviço de Arquivos a autorização. Ver conflito C4. |
| 10 | Mover, copiar e colar arquivos | Arquivos | Lista de 2026-10-02 | posterior | precisa de Feature Spec | `FEAT-ARQ-004` | |

### 3.5 Consultas

A lista de 2026-10-02 trata a busca dentro de cada entidade: propriedades, setores, cargos, perfis, usuários e arquivos. As consultas da seção 13 do Mapa correspondem a esses itens, exceto a consulta de pré-cadastros, registrada na seção 4. O detalhamento da busca, e a definição entre busca por módulo e consulta global, ficam na seção 5.

## 4. Itens do Mapa do Módulo sem correspondência na lista

Os itens abaixo estão na seção 13 do Mapa do Módulo e não aparecem na lista de 2026-10-02. Em 2026-10-03, Eduardo Kipper decidiu a inclusão ou o descarte de cada um, com o motivo registrado na coluna "Decisão".

| Área do Mapa | Item | Correspondência provável | Decisão |
|---|---|---|---|
| Usuários — Pré-cadastros | Salvar rascunho | — | Descartado. Fluxo definido por Eduardo Kipper em 2026-10-03: o gerente envia o pré-cadastro, e o RH o analisa, solicita os dados ao candidato e faz o cadastro, sem rascunho |
| Usuários — Pré-cadastros | Enviar para análise | Pré-cadastro, seção 3.3, item 1 | Incluído: o gerente envia o pré-cadastro ao RH, conforme a `FEAT-USER-001` |
| Usuários — Pré-cadastros | Corrigir pré-cadastro devolvido | — | Descartado. Fluxo definido por Eduardo Kipper em 2026-10-03: o gerente envia o pré-cadastro, e o RH o analisa, solicita os dados ao candidato e faz o cadastro, sem devolução |
| Usuários — Pré-cadastros | Reenviar para análise | — | Descartado. Fluxo definido por Eduardo Kipper em 2026-10-03: o gerente envia o pré-cadastro, e o RH o analisa, solicita os dados ao candidato e faz o cadastro, sem devolução |
| Usuários — Pré-cadastros | Visualizar histórico do pré-cadastro | Histórico do usuário, seção 3.3, item 10 | Incluído no histórico do usuário, conforme a `FEAT-USER-007` |
| Usuários — Aprovação RH | Visualizar pré-cadastros pendentes, conferir dados, aprovar, devolver, reprovar e registrar decisão | Pré-cadastro, seção 3.3, item 1 | Visualizar e conferir: incluídos na `FEAT-USER-001`. Aprovar, devolver, reprovar e registrar decisão: descartados. Fluxo definido por Eduardo Kipper em 2026-10-03: o gerente envia o pré-cadastro, e o RH o analisa, solicita os dados ao candidato e faz o cadastro |
| Usuários — Cadastro efetivo | Gerar cadastro após aprovação | Cadastro de usuário, seção 3.3, item 3 | Incluído: o RH faz o cadastro a partir do pré-cadastro, sem aprovação, conforme a `FEAT-USER-002` |
| Usuários — Cadastro efetivo | Complementar dados do usuário | Cadastro de usuário, seção 3.3, item 3 | Incluído: o RH completa os dados solicitados ao candidato, conforme a `FEAT-USER-002` |
| Usuários — Cadastro efetivo | Vincular propriedade, setor e cargo | Cadastro de usuário, seção 3.3, item 3 | Incluído no vínculo oficial, conforme a `FEAT-USER-002` |
| Usuários — Cadastro efetivo | Vincular gestor | — | Descartado. O gestor é derivado da estrutura, e não cadastrado, conforme `RB-GCA-105`; ver conflito C3 |
| Usuários — Cadastro efetivo | Ativar usuário | Link de acesso, seção 3.3, item 4 | Incluído no link de acesso, conforme a `FEAT-USER-003` |
| Usuários | Visualizar arquivos do usuário | — | Descartado por Eduardo Kipper em 2026-10-03. Os documentos do usuário aparecem no cadastro, conforme a `FEAT-USER-002`, e os arquivos se organizam por pastas e etiquetas |
| Estrutura Organizacional — Hierarquia | Visualizar estrutura, vínculos e gestores | — | Descartado por Eduardo Kipper em 2026-10-03. A hierarquia continua nas regras e na derivação do gestor, sem tela própria |
| Perfis e Permissões | Editar perfil | Vincular permissões ao perfil, seção 3.2, item 4 | Incluído: alterar as permissões do perfil está na `FEAT-USER-010`. Falta definir se nome e descrição são editáveis, conforme a `FEAT-USER-009` |
| Perfis e Permissões | Matriz de permissões | Vincular permissões ao perfil, seção 3.2, item 4 | Incluído: o Mapa descreve a matriz como visualizar e controlar permissões por módulo, funcionalidade e ação, que é a `FEAT-USER-010`, confirmado por Eduardo Kipper em 2026-10-03 |
| Perfis e Permissões | Usuários vinculados ao perfil | Detalhar perfil, seção 3.2, item 3 | Incluído no detalhe do perfil, conforme a `FEAT-USER-009` |
| Arquivos | Arquivos por pré-cadastro | — | Descartado por Eduardo Kipper em 2026-10-03. Os arquivos se organizam por pastas e etiquetas |
| Arquivos | Arquivos por usuário | — | Descartado por Eduardo Kipper em 2026-10-03. Os arquivos se organizam por pastas e etiquetas |
| Arquivos | Categorizar arquivo | Etiquetar arquivos, seção 3.4, item 7 | Incluído nas etiquetas, conforme a `FEAT-ARQ-004`. A relação com as categorias fixas do Mapa é o conflito C5 |
| Arquivos | Vincular arquivo a pré-cadastro, usuário, propriedade ou setor | — | Descartado por Eduardo Kipper em 2026-10-03. Os arquivos se organizam por pastas e etiquetas |
| Arquivos | Baixar arquivo | Pré-visualizar arquivo, seção 3.4, item 3 | PENDENTE. Falta definir se baixar é permissão distinta de visualizar, conforme a `FEAT-ARQ-002` |
| Consultas | Consultar pré-cadastros | Pré-cadastro, seção 3.3, item 1 | Incluído: o RH consulta os pré-cadastros recebidos, conforme a `FEAT-USER-001` |

## 5. Busca

> **PENDENTE:** preencher na etapa 032.3, para Estrutura Organizacional, Usuários e Arquivos, as entidades pesquisáveis, os campos de busca, os filtros, a ordenação, a paginação e a permissão e o escopo que limitam o resultado.

Na seleção do recorte de 2026-10-02, feita por Bianca Volpato, a busca da entrega de 23/10 é feita dentro de cada módulo, como posiciona a lista de 2026-10-02. A consulta global entre módulos, prevista na área Consultas do Mapa do Módulo, fica para depois de 23/10. Pelo [ADR-001 — Persistência por microsserviço](../../02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md), cada serviço tem banco próprio, e uma consulta global exigiria agregação entre serviços ou índice compartilhado, decisão que precisaria de ADR próprio. A oportunidade está registrada como proposta no [Discovery de busca global entre módulos](../discovery-e-pesquisas/discovery-de-busca-global-entre-modulos.md).

## 6. Conflitos entre fontes

Conflitos identificados no levantamento. A etapa 032.4 completa esta lista.

| # | Conflito | Fontes envolvidas |
|---|---|---|
| C1 | Dono de perfil e permissão. O ADR-007 aprovado atribui papel, permissão e vínculos de acesso a Estrutura Organizacional, e o ADR-013 aprovado fixa sete códigos de papel. A decisão de 2026-10-02 atribui perfis ao módulo de Usuários, sem limite de quantidade, com permissões criadas por cada módulo. As novas versões dos ADRs aguardam aprovação, e a TASK-ORG-007 e a TASK-DOC-031 precisam ser revistas. | ADR-007; ADR-013; TASK-ORG-007; TASK-DOC-031; Lista de 2026-10-02 |
| C2 | Etapas do cadastro de usuário. O Mapa prevê pré-cadastro pelo gerente, aprovação pelo RH e cadastro efetivo. A lista traz pré-cadastro com telefone e e-mail, cadastro com documentos e link de acesso, sem aprovação pelo RH. **Resolvido em 2026-10-03** por Eduardo Kipper: o gerente envia o pré-cadastro, o RH o analisa, solicita os dados cadastrais ao candidato e faz o cadastro; não há aprovação, devolução nem reprovação. | Mapa, seções 6.5, 11 e 13; Lista de 2026-10-02 |
| C3 | Múltiplos vínculos e gestor derivado. O Mapa prevê "Vincular gestor" como ação do cadastro efetivo. A seção 23.4 das [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md#234-revisão-dos-casos-de-uso-originais-após-as-decisões-de-negócio) define um único vínculo oficial Propriedade + Setor + Cargo e um gestor derivado do responsável principal, e não cadastrado manualmente. | Mapa, seções 6.1, 11.3 e 13; Regras de negócio de Estrutura Organizacional, seção 23.4 (em revisão) |
| C4 | Cargo e perfil. A seção 4 do Mapa prevê "controlar permissões por perfil, cargo ou necessidade de uso". O ADR-020 reserva `role` ao perfil de autorização e usa `jobTitle` para cargo, e o ADR-007 concede permissões apenas por perfil. As permissões por pasta e arquivo da seção 3.4, item 9, também precisam ser compatibilizadas com esse modelo. **Resolvido em 2026-10-03** por Eduardo Kipper: as permissões são concedidas apenas pelo perfil, que define a permissão e o escopo; o cargo não concede permissão. | Mapa, seção 4; ADR-007; ADR-020; Lista de 2026-10-02 |
| C5 | Categorias e etiquetas de arquivo. O Mapa prevê categorias fixas, como documento pessoal e contrato. A lista traz etiquetas e pastas. | Mapa, seção 6.3; Lista de 2026-10-02 |
| C6 | Situações do usuário. O Mapa prevê Ativo, Pendente, Inativo e Bloqueado. A lista acrescenta motivo de inativação e lista restritiva, que não aparecem em nenhuma fonte. A seção 23.3 das Regras de negócio de Estrutura Organizacional deixa em aberto o efeito de Bloqueado. | Mapa, seção 8; Regras de negócio de Estrutura Organizacional, seção 23.3 (em revisão); Lista de 2026-10-02 |
| C7 | Histórico. A lista traz histórico em todas as entidades, e o [ADR-008 — Retenção e integridade da auditoria](../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md) define a auditoria. Falta definir se o histórico exibido na tela é a consulta à auditoria ou um registro próprio de cada módulo. | ADR-008; Lista de 2026-10-02 |

## 7. Feature Specs a criar

Em 2026-10-02, a pedido de Eduardo Kipper, foram rascunhadas Feature Specs para todas as funcionalidades do inventário, agrupadas por entidade, antes da seleção do recorte. Todas estão em `rascunhos/` e aguardam validação.

| Identificador | Título | Módulo | Linhas do inventário |
| --- | --- | --- | --- |
| [FEAT-ORG-001](../../03-modulos/estrutura-organizacional/features/feat-org-001-cadastro-e-manutencao-de-propriedades.md) | Cadastro e manutenção de propriedades | Estrutura Organizacional | Propriedades 1 a 5 |
| [FEAT-ORG-002](../../03-modulos/estrutura-organizacional/features/feat-org-002-vinculo-de-setores-a-propriedade.md) | Vínculo de setores à propriedade | Estrutura Organizacional | Propriedades 6 |
| [FEAT-ORG-003](../../03-modulos/estrutura-organizacional/features/feat-org-003-cadastro-e-manutencao-de-setores.md) | Cadastro e manutenção de setores e relatório do setor | Estrutura Organizacional | Setores 1 a 5 |
| [FEAT-ORG-004](../../03-modulos/estrutura-organizacional/features/feat-org-004-vinculo-de-cargos-ao-setor.md) | Vínculo de cargos ao setor | Estrutura Organizacional | Setores 6 |
| [FEAT-ORG-005](../../03-modulos/estrutura-organizacional/features/feat-org-005-catalogo-de-cargos.md) | Catálogo de cargos e colaboradores do cargo | Estrutura Organizacional | Cargos 1 a 5 e 7 |
| [FEAT-ORG-006](../../03-modulos/estrutura-organizacional/features/feat-org-006-historico-da-estrutura-organizacional.md) | Histórico de propriedades, setores e cargos | Estrutura Organizacional | Propriedades 9; Setores 7; Cargos 6 |
| [FEAT-ORG-007](../../03-modulos/estrutura-organizacional/features/feat-org-007-busca-na-estrutura-organizacional.md) | Busca de propriedades, setores e cargos | Estrutura Organizacional | Propriedades 10; Setores 8; Cargos 8 |
| [FEAT-USER-001](../../03-modulos/usuarios/features/feat-user-001-pre-cadastro-de-usuario.md) | Pré-cadastro de usuário | Usuários | 3.3, item 1 |
| [FEAT-USER-002](../../03-modulos/usuarios/features/feat-user-002-cadastro-de-usuario-com-documentos.md) | Cadastro de usuário com documentos | Usuários | 3.3, item 3 |
| [FEAT-USER-003](../../03-modulos/usuarios/features/feat-user-003-link-de-acesso.md) | Link de acesso para o novo usuário | Usuários | 3.3, item 4 |
| [FEAT-USER-004](../../03-modulos/usuarios/features/feat-user-004-consulta-e-edicao-de-usuarios.md) | Consulta e edição de usuários | Usuários | 3.3, itens 5, 6 e 8 |
| [FEAT-USER-005](../../03-modulos/usuarios/features/feat-user-005-transferencia-de-usuario.md) | Transferência de usuário | Usuários | Propriedades 7 |
| [FEAT-USER-006](../../03-modulos/usuarios/features/feat-user-006-inativacao-de-usuario.md) | Inativação de usuário com motivo e lista restritiva | Usuários | Propriedades 8; 3.3, item 7 |
| [FEAT-USER-007](../../03-modulos/usuarios/features/feat-user-007-historico-de-usuarios-e-perfis.md) | Histórico de usuários e perfis | Usuários | 3.2, item 6; 3.3, item 10 |
| [FEAT-USER-008](../../03-modulos/usuarios/features/feat-user-008-busca-de-usuarios-e-perfis.md) | Busca de usuários e perfis | Usuários | 3.2, item 5; 3.3, item 2 |
| [FEAT-USER-009](../../03-modulos/usuarios/features/feat-user-009-gestao-de-perfis.md) | Gestão de perfis de acesso | Usuários | 3.2, itens 1 a 3 |
| [FEAT-USER-010](../../03-modulos/usuarios/features/feat-user-010-vinculo-de-permissoes-ao-perfil.md) | Vínculo de permissões ao perfil | Usuários | 3.2, item 4 |
| [FEAT-USER-011](../../03-modulos/usuarios/features/feat-user-011-vinculo-de-perfil-ao-usuario.md) | Vínculo de perfil ao usuário | Usuários | 3.3, item 9 |
| [FEAT-ARQ-001](../../03-modulos/arquivos/features/feat-arq-001-envio-de-arquivo.md) | Envio de arquivo com detalhes | Arquivos | 3.4, item 2 |
| [FEAT-ARQ-002](../../03-modulos/arquivos/features/feat-arq-002-pre-visualizacao-de-arquivo.md) | Pré-visualização de arquivo | Arquivos | 3.4, item 3 |
| [FEAT-ARQ-003](../../03-modulos/arquivos/features/feat-arq-003-alteracao-e-exclusao-de-arquivo.md) | Alteração e exclusão de arquivo | Arquivos | 3.4, itens 4 e 5 |
| [FEAT-ARQ-004](../../03-modulos/arquivos/features/feat-arq-004-organizacao-em-pastas-e-etiquetas.md) | Organização em pastas e etiquetas | Arquivos | 3.4, itens 7, 8 e 10 |
| [FEAT-ARQ-005](../../03-modulos/arquivos/features/feat-arq-005-permissoes-de-visualizacao.md) | Permissões de visualização de pastas e arquivos | Arquivos | 3.4, item 9 |
| [FEAT-ARQ-006](../../03-modulos/arquivos/features/feat-arq-006-historico-do-arquivo.md) | Histórico do arquivo | Arquivos | 3.4, item 6 |
| [FEAT-ARQ-007](../../03-modulos/arquivos/features/feat-arq-007-busca-de-arquivos.md) | Busca de arquivos | Arquivos | 3.4, item 1 |

> **PENDENTE:** depois da seleção do recorte, marcar quais destas Feature Specs entram na entrega de 23/10 e ajustar as que tratarem de funcionalidades com recorte `posterior` ou `fora do produto`.

## 8. Validação do recorte

> **PENDENTE:** registrar o nome do solicitante e a data em que o recorte foi validado.

## 9. Pendências

> **PENDENTE:** validar com Eduardo Kipper o recorte da seção 3, selecionado em 2026-10-02.

> **PENDENTE:** definir como os usuários cadastrados na entrega de 23/10 recebem acesso, já que só existe o perfil `admin` e o vínculo de perfil ao usuário, seção 3.3, item 9, ficou para depois.

> **PENDENTE:** definir se o envio de documentos no cadastro de usuário, seção 3.3, item 3, entra em 23/10, já que o Serviço de Arquivos entra limitado a fotos.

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
