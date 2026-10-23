---
tipo: produto
status: aprovado
modulo:
  - estrutura-organizacional
  - usuarios
  - arquivos
area: produto
atualizado_em: 2026-10-22
aprovado_por: Guilherme Fischer
aprovado_em: 2026-10-23
tags:
  - status/aprovado
  - tipo/produto
  - area/produto
  - modulo/estrutura-organizacional
  - modulo/usuarios
  - modulo/arquivos
---

# Inventário de funcionalidades — Gestão de Cadastros, Acessos e Arquivos

## 1. Objetivo

Este inventário lista as funcionalidades de Estrutura Organizacional, Perfis e Permissões, Usuários e Arquivos, com o módulo dono, o recorte do MVP e a cobertura documental de cada uma. É o entregável da [TASK-DOC-032 — Definir as funcionalidades de Usuários, Estrutura Organizacional e Arquivos, incluindo a busca](../../09-tasks/documentacao/task-doc-032-definir-funcionalidades-de-usuarios-estrutura-e-arquivos.md).

O comportamento de cada funcionalidade está nas Feature Specs da seção 7. Este documento guarda apenas o que não está nelas: a lista, o recorte, a cobertura, as decisões sobre os itens do Mapa do Módulo e os conflitos entre fontes.

| Etapa | Conteúdo | Situação |
|---|---|---|
| 032.1 | Funcionalidades e módulo dono, seção 3 | Preenchida em 2026-10-02 |
| 032.2 | Recorte e cobertura, seção 3 | Recorte selecionado por Bianca Volpato em 2026-10-02 e validado por Eduardo Kipper em 2026-10-07 |
| 032.3 | Busca, seção 5 | Busca por módulo decidida em 2026-10-02; detalhes nas Feature Specs |
| 032.4 | Conflitos entre fontes, seção 6 | Registrados; C2 e C4 resolvidos em 2026-10-03 |
| 032.5 | Feature Specs, seção 7 | Rascunhadas em 2026-10-02 |
| 032.6 | Validação do recorte, seção 8 | Validado em 2026-10-07 |

## 2. Fontes e valores

**Fonte principal:** a lista de funcionalidades elaborada por Eduardo Kipper e Bianca Volpato e informada por Eduardo Kipper em 2026-10-02, citada nas tabelas como "Lista de 2026-10-02". **Fonte complementar:** a [seção 13 do Mapa do Módulo — Gestão de Cadastros, Acessos e Arquivos](../../05-experiencia-do-usuario/sitemap/mapa-do-modulo-gestao-de-cadastros-acessos-e-arquivos.md#13-mapa-visual-simplificado) (status: em revisão).

**Recorte:** `entrega de 23/10`, que corresponde ao MVP, `posterior` ou `fora do produto`.

**Cobertura:** `coberta por Task existente`, `precisa de Feature Spec` ou `depende de decisão`.

## 3. Funcionalidades por módulo

### 3.1 Estrutura Organizacional

#### Propriedades

| # | Funcionalidade | Módulo dono | Fonte | Recorte | Cobertura | Task ou Feature Spec | Observação |
|---|---|---|---|---|---|---|---|
| 1 | Cadastrar propriedade, com envio de foto | Estrutura Organizacional | Lista de 2026-10-02; Mapa, seção 13; ADR-015 | entrega de 23/10 | precisa de Feature Spec | `TASK-ORG-001` (parcial); `FEAT-ORG-001` | |
| 2 | Detalhar propriedade | Estrutura Organizacional | Lista de 2026-10-02; Mapa, seção 13 | entrega de 23/10 | precisa de Feature Spec | `FEAT-ORG-001` | |
| 3 | Editar propriedade | Estrutura Organizacional | Lista de 2026-10-02; Mapa, seção 13 | entrega de 23/10 | precisa de Feature Spec | `TASK-ORG-002` (parcial); `FEAT-ORG-001` | |
| 4 | Listar propriedades | Estrutura Organizacional | Lista de 2026-10-02; Mapa, seção 13 | entrega de 23/10 | precisa de Feature Spec | `TASK-ORG-005` (parcial); `FEAT-ORG-001` | |
| 5 | Inativar propriedade | Estrutura Organizacional | Lista de 2026-10-02; ADR-016 | entrega de 23/10 | precisa de Feature Spec | `FEAT-ORG-001` | |
| 6 | Vincular setores à propriedade e detalhar o setor vinculado | Estrutura Organizacional | Lista de 2026-10-02 | entrega de 23/10 | coberta por Task existente | `TASK-ORG-002`; `FEAT-ORG-002` | |
| 7 | Transferir usuários | Usuários | Lista de 2026-10-02; ADR-016 | entrega de 23/10 | precisa de Feature Spec | `FEAT-USER-005` | Aparece na tela da propriedade. Recorte antecipado de `posterior` por decisão de Eduardo Kipper em 2026-10-22, para destravar os testes sem mocks (`TASK-USER-017`) |
| 8 | Inativar usuários a partir da propriedade | Usuários | Lista de 2026-10-02; ADR-016 | posterior | coberta por Task existente | `TASK-USER-002`; `FEAT-USER-006` | Mesma operação da seção 3.3, item 7 |
| 9 | Histórico da propriedade | Estrutura Organizacional | Lista de 2026-10-02 | posterior | precisa de Feature Spec | `FEAT-ORG-006` | Conflito C7 |
| 10 | Buscar propriedades, com filtro | Estrutura Organizacional | Lista de 2026-10-02; Mapa, seção 13 | entrega de 23/10 | precisa de Feature Spec | `FEAT-ORG-007` | |

#### Setores

| # | Funcionalidade | Módulo dono | Fonte | Recorte | Cobertura | Task ou Feature Spec | Observação |
|---|---|---|---|---|---|---|---|
| 1 | Gerar relatório do setor | Estrutura Organizacional | Lista de 2026-10-02; ADR-018 | entrega de 23/10 | coberta por Task existente | `TASK-ORG-003`; `FEAT-ORG-003` | |
| 2 | Cadastrar setor | Estrutura Organizacional | Lista de 2026-10-02; Mapa, seção 13 | entrega de 23/10 | precisa de Feature Spec | `FEAT-ORG-003` | |
| 3 | Detalhar setor | Estrutura Organizacional | Lista de 2026-10-02 | entrega de 23/10 | precisa de Feature Spec | `TASK-ORG-002` (parcial); `FEAT-ORG-003` | |
| 4 | Editar setor | Estrutura Organizacional | Lista de 2026-10-02; Mapa, seção 13 | entrega de 23/10 | precisa de Feature Spec | `TASK-ORG-002` (parcial); `FEAT-ORG-003` | |
| 5 | Listar setores | Estrutura Organizacional | Lista de 2026-10-02; Mapa, seção 13 | entrega de 23/10 | precisa de Feature Spec | `FEAT-ORG-003` | |
| 6 | Vincular cargos ao setor e detalhar o cargo vinculado | Estrutura Organizacional | Lista de 2026-10-02 | entrega de 23/10 | precisa de Feature Spec | `FEAT-ORG-004` | |
| 7 | Histórico do setor | Estrutura Organizacional | Lista de 2026-10-02 | posterior | precisa de Feature Spec | `FEAT-ORG-006` | Conflito C7 |
| 8 | Buscar setores, com filtro | Estrutura Organizacional | Lista de 2026-10-02; Mapa, seção 13 | entrega de 23/10 | precisa de Feature Spec | `FEAT-ORG-007` | |

#### Cargos

| # | Funcionalidade | Módulo dono | Fonte | Recorte | Cobertura | Task ou Feature Spec | Observação |
|---|---|---|---|---|---|---|---|
| 1 | Listar cargos | Estrutura Organizacional | Lista de 2026-10-02; Mapa, seção 13; ADR-020 | entrega de 23/10 | coberta por Task existente | `TASK-ORG-004`; `FEAT-ORG-005` | |
| 2 | Cadastrar cargo | Estrutura Organizacional | Lista de 2026-10-02; Mapa, seção 13; ADR-020 | entrega de 23/10 | coberta por Task existente | `TASK-ORG-004`; `FEAT-ORG-005` | |
| 3 | Detalhar cargo | Estrutura Organizacional | Lista de 2026-10-02; ADR-020 | entrega de 23/10 | coberta por Task existente | `TASK-ORG-004`; `FEAT-ORG-005` | |
| 4 | Editar cargo | Estrutura Organizacional | Lista de 2026-10-02; Mapa, seção 13; ADR-020 | entrega de 23/10 | coberta por Task existente | `TASK-ORG-004`; `FEAT-ORG-005` | |
| 5 | Inativar cargo | Estrutura Organizacional | Lista de 2026-10-02; ADR-020 | entrega de 23/10 | coberta por Task existente | `TASK-ORG-004`; `FEAT-ORG-005` | |
| 6 | Histórico do cargo | Estrutura Organizacional | Lista de 2026-10-02 | posterior | precisa de Feature Spec | `FEAT-ORG-006` | Conflito C7 |
| 7 | Visualizar colaboradores do cargo | Estrutura Organizacional | Lista de 2026-10-02; ADR-016 | posterior | precisa de Feature Spec | `FEAT-ORG-005` | |
| 8 | Buscar cargos, com filtro | Estrutura Organizacional | Lista de 2026-10-02; Mapa, seção 13 | entrega de 23/10 | coberta por Task existente | `TASK-ORG-004` (parcial); `FEAT-ORG-007` | |

### 3.2 Perfis e Permissões

Braço do módulo de Usuários, conforme a revisão de 2026-10-02 do [ADR-007 — Modelo de autorização](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md), aprovada em 2026-10-03. Ver conflito C1.

No recorte de 2026-10-02, o MVP tem somente o perfil `admin`, com todas as permissões liberadas. A criação e a gestão dos demais perfis ficam para depois.

| # | Funcionalidade | Módulo dono | Fonte | Recorte | Cobertura | Task ou Feature Spec | Observação |
|---|---|---|---|---|---|---|---|
| 1 | Criar perfil | Usuários | Lista de 2026-10-02; Mapa, seção 13 | posterior | precisa de Feature Spec | `FEAT-USER-009` | |
| 2 | Listar perfis | Usuários | Lista de 2026-10-02; Mapa, seção 13 | posterior | precisa de Feature Spec | `FEAT-USER-009` | |
| 3 | Detalhar perfil e listar as permissões dele | Usuários | Lista de 2026-10-02; Mapa, seção 13 | posterior | precisa de Feature Spec | `FEAT-USER-009` | |
| 4 | Vincular permissões ao perfil | Usuários | Lista de 2026-10-02; Mapa, seção 13 | posterior | precisa de Feature Spec | `FEAT-USER-010` | |
| 5 | Buscar perfis | Usuários | Lista de 2026-10-02; Mapa, seção 13 | posterior | precisa de Feature Spec | `FEAT-USER-008` | |
| 6 | Histórico do perfil | Usuários | Lista de 2026-10-02; Mapa, seção 13 | posterior | precisa de Feature Spec | `FEAT-USER-007` | Conflito C7 |
| 7 | Consultar os usuários de um perfil | Usuários | Mapa do Módulo (seção 4) | posterior | depende de decisão | `FEAT-USER-009` | Retirada do MVP por decisão de Eduardo Kipper de 2026-10-18; levantar após o MVP, conforme a pendência da `FEAT-USER-009` |

### 3.3 Usuários

| # | Funcionalidade | Módulo dono | Fonte | Recorte | Cobertura | Task ou Feature Spec | Observação |
|---|---|---|---|---|---|---|---|
| 1 | ~~Fazer o pré-cadastro, com nome, breve descrição da pessoa, telefone, e-mail e CPF opcional~~ | Usuários | Lista de 2026-10-02; Mapa, seção 13 | — | — | `FEAT-USER-001` (obsoleta) | Substituído pelo convite (item 11), por decisão de Eduardo Kipper de 2026-10-06 (TASK-DOC-041) |
| 2 | Buscar usuários | Usuários | Lista de 2026-10-02; Mapa, seção 13 | entrega de 23/10 | precisa de Feature Spec | `FEAT-USER-008` | |
| 3 | ~~Cadastrar usuário, com envio de documentos~~ | Usuários | Lista de 2026-10-02; Mapa, seção 13 | — | — | `FEAT-USER-002` (obsoleta) | Substituído pelo convite, pelo autocadastro e pelo perfil próprio (itens 11 a 14), por decisão de Eduardo Kipper de 2026-10-06 (TASK-DOC-041) |
| 4 | ~~Enviar link de acesso, com o login temporário e o download do aplicativo~~ | Usuários | Lista de 2026-10-02 | — | — | `FEAT-USER-003` (obsoleta) | Substituído pelo convite e pelo primeiro acesso (itens 11 e 12), por decisão de Eduardo Kipper de 2026-10-06 (TASK-DOC-041) |
| 5 | Listar usuários | Usuários | Lista de 2026-10-02; Mapa, seção 13 | entrega de 23/10 | precisa de Feature Spec | `FEAT-USER-004` | |
| 6 | Detalhar usuário | Usuários | Lista de 2026-10-02; Mapa, seção 13 | entrega de 23/10 | precisa de Feature Spec | `FEAT-USER-004` | |
| 7 | Inativar usuário, com motivo e bloqueio por lista restritiva conforme o motivo | Usuários | Lista de 2026-10-02; Mapa, seção 13; ADR-016 | entrega de 23/10 | depende de decisão | `TASK-USER-002` (parcial); `FEAT-USER-006` | Conflito C6 |
| 8 | Editar dados do usuário | Usuários | Lista de 2026-10-02; Mapa, seção 13 | posterior | precisa de Feature Spec | `FEAT-USER-004` | |
| 9 | Vincular perfil ao usuário | Usuários | Lista de 2026-10-02; Mapa, seção 13 | posterior | precisa de Feature Spec | `FEAT-USER-011` | |
| 10 | Histórico do usuário | Usuários | Lista de 2026-10-02; Mapa, seção 13 | posterior | precisa de Feature Spec | `FEAT-USER-007` | Conflito C7 |
| 11 | Convidar funcionário, com e-mail, propriedade, setor, cargo e data de admissão; reenviar e cancelar o convite | Usuários | decisão de Eduardo Kipper de 2026-10-06 (TASK-DOC-041) | entrega de 23/10 | precisa de Feature Spec | `FEAT-USER-012` | Recorte decidido por Eduardo Kipper em 2026-10-07 |
| 12 | Fazer o primeiro acesso com a senha temporária e trocar a senha | Autenticação e Acessos | decisão de Eduardo Kipper de 2026-10-06 (TASK-DOC-041) | entrega de 23/10 | precisa de Feature Spec | `FEAT-AUTH-009` | Recorte decidido por Eduardo Kipper em 2026-10-07 |
| 13 | Fazer o autocadastro, com nome, sobrenome, CPF, telefone, endereço e foto opcional | Usuários | decisão de Eduardo Kipper de 2026-10-06 (TASK-DOC-041) | entrega de 23/10 | precisa de Feature Spec | `FEAT-USER-013` | Recorte decidido por Eduardo Kipper em 2026-10-07 |
| 14 | Editar os dados do próprio perfil e anexar documentos opcionais | Usuários | decisão de Eduardo Kipper de 2026-10-06 (TASK-DOC-041) | entrega de 23/10 | precisa de Feature Spec | `FEAT-USER-014` | Recorte decidido por Eduardo Kipper em 2026-10-07; documentos dependem de `INV-001` |

### 3.4 Arquivos

| # | Funcionalidade | Módulo dono | Fonte | Recorte | Cobertura | Task ou Feature Spec | Observação |
|---|---|---|---|---|---|---|---|
| 1 | Buscar arquivos, com filtro | Arquivos | Lista de 2026-10-02; Mapa, seção 13 | entrega de 23/10 | precisa de Feature Spec | `FEAT-ARQ-007` | |
| 2 | Anexar arquivo, com detalhes | Arquivos | Lista de 2026-10-02; Mapa, seção 13 | entrega de 23/10 | depende de decisão | `TASK-ARQ-001`, `TASK-ARQ-002` (parcial); `FEAT-ARQ-001` | `INV-001` |
| 3 | Pré-visualizar arquivo | Arquivos | Lista de 2026-10-02; Mapa, seção 13 | entrega de 23/10 | precisa de Feature Spec | `TASK-ARQ-001` (parcial); `FEAT-ARQ-002` | |
| 4 | Excluir arquivo | Arquivos | Lista de 2026-10-02 | posterior | depende de decisão | `FEAT-ARQ-003` | `INV-001` |
| 5 | Alterar arquivo | Arquivos | Lista de 2026-10-02; Mapa, seção 13 | posterior | precisa de Feature Spec | `FEAT-ARQ-003` | |
| 6 | Histórico do arquivo | Arquivos | Lista de 2026-10-02; Mapa, seção 13 | posterior | precisa de Feature Spec | `FEAT-ARQ-006` | Conflito C7 |
| 7 | Etiquetar arquivos | Arquivos | Lista de 2026-10-02 | posterior | precisa de Feature Spec | `FEAT-ARQ-004` | Conflito C5 |
| 8 | Organizar arquivos em pastas | Arquivos | Lista de 2026-10-02 | posterior | precisa de Feature Spec | `FEAT-ARQ-004` | Conflito C5 |
| 9 | Definir permissões de visualização de pastas e arquivos | Arquivos | Lista de 2026-10-02; Mapa, seção 13; ADR-003 | posterior | depende de decisão | `FEAT-ARQ-005` | Conflito C4, resolvido |
| 10 | Mover, copiar e colar arquivos | Arquivos | Lista de 2026-10-02 | posterior | precisa de Feature Spec | `FEAT-ARQ-004` | |

## 4. Itens do Mapa do Módulo fora da lista

Itens da seção 13 do Mapa do Módulo que não estão na lista de 2026-10-02, com a decisão de Eduardo Kipper de 2026-10-03.

| Área do Mapa | Item | Decisão |
|---|---|---|
| Pré-cadastros | Salvar rascunho, corrigir pré-cadastro devolvido e reenviar para análise | Descartados: o fluxo do pré-cadastro não tem rascunho nem devolução (conflito C2) |
| Pré-cadastros | Enviar para análise | Substituído pelo envio do convite, na `FEAT-USER-012` |
| Pré-cadastros | Visualizar histórico do pré-cadastro | Substituído pelo histórico do convite, na `FEAT-USER-012` e na `FEAT-USER-007` |
| Aprovação RH | Visualizar pré-cadastros pendentes e conferir dados | Descartados em 2026-10-06: o RH não participa do cadastro; quem convidou vê os convites pendentes na `FEAT-USER-012` |
| Aprovação RH | Aprovar, devolver, reprovar e registrar decisão | Descartados: o fluxo do pré-cadastro não tem aprovação (conflito C2) |
| Cadastro efetivo | Gerar cadastro, complementar dados e vincular propriedade, setor e cargo | Substituídos: o vínculo vem do convite (`FEAT-USER-012`) e os dados, do autocadastro (`FEAT-USER-013`) |
| Cadastro efetivo | Vincular gestor | Descartado: o gestor é derivado, conforme `RN-ORG-113` (conflito C3) |
| Cadastro efetivo | Ativar usuário | Substituído: o usuário passa a ativo ao concluir o autocadastro (`FEAT-USER-013`) |
| Usuários | Visualizar arquivos do usuário | Descartado: os arquivos se organizam por pastas e etiquetas |
| Hierarquia | Visualizar estrutura, vínculos e gestores | Descartado: a hierarquia continua nas regras e na derivação do gestor, sem tela própria |
| Perfis e Permissões | Editar perfil e matriz de permissões | Incluídos na `FEAT-USER-010` |
| Perfis e Permissões | Usuários vinculados ao perfil | Adiado: item 7 da seção 3.2, recorte `posterior` |
| Arquivos | Arquivos por pré-cadastro (descontinuado), arquivos por usuário e vincular arquivo a registro | Descartados: os arquivos se organizam por pastas e etiquetas |
| Arquivos | Categorizar arquivo | Incluído nas etiquetas da `FEAT-ARQ-004` (conflito C5) |
| Arquivos | Baixar arquivo | PENDENTE: definir se baixar é permissão distinta de visualizar, conforme a `FEAT-ARQ-002` |
| Consultas | Consultar pré-cadastros | Substituído pela lista de convites pendentes, na `FEAT-USER-012` |

## 5. Busca

No recorte de 2026-10-02, Bianca Volpato decidiu que a busca é feita dentro de cada módulo. A busca global entre módulos não faz parte do MVP e está registrada como proposta no [Discovery de busca global entre módulos](../discovery-e-pesquisas/discovery-de-busca-global-entre-modulos.md).

| Módulo | Entidades pesquisáveis | Campos, filtros e permissão | Ordenação e paginação |
| --- | --- | --- | --- |
| Estrutura Organizacional | Propriedades, setores e cargos | `FEAT-ORG-007` | PENDENTE: campos de ordenação e tamanho máximo de página |
| Usuários | Usuários; perfis fora do MVP | `FEAT-USER-008` | PENDENTE |
| Arquivos | Arquivos | `FEAT-ARQ-007` | PENDENTE |

## 6. Conflitos entre fontes

| # | Conflito | Situação |
|---|---|---|
| C1 | Dono de perfil e permissão: o ADR-007 e o ADR-013 aprovados atribuem perfis a Estrutura Organizacional, com sete papéis fixos; a decisão de 2026-10-02 os leva ao módulo de Usuários, sem limite de perfis | Resolvido em 2026-10-03 com a aprovação das revisões do ADR-007 e do ADR-013 |
| C2 | Etapas do cadastro: o Mapa prevê aprovação pelo RH; a lista não | Resolvido em 2026-10-03 por Eduardo Kipper na `FEAT-USER-001`; superado em 2026-10-06 pelo cadastro por convite, sem RH (`FEAT-USER-012`) |
| C3 | Múltiplos vínculos e gestor: o Mapa prevê "Vincular gestor"; a seção 23.4 das [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md#234-revisão-dos-casos-de-uso-originais-após-as-decisões-de-negócio) define um único vínculo oficial e o gestor derivado (em revisão) | Aberto: os casos de uso precisam ser revistos |
| C4 | Cargo e perfil: o Mapa prevê permissões por perfil ou cargo; o ADR-020 reserva `role` ao perfil, e o ADR-007 concede permissões só por perfil | Resolvido em 2026-10-03 por Eduardo Kipper: permissões só pelo perfil, com permissão e escopo; registrado na `FEAT-ARQ-005` |
| C5 | Organização de arquivos: o Mapa prevê categorias fixas; a lista traz pastas e etiquetas | Aberto |
| C6 | Situações do usuário: o Mapa prevê ativo, pendente, inativo e bloqueado; a lista acrescenta motivo de inativação e lista restritiva, sem fonte | Aberto |
| C7 | Histórico: a lista traz histórico em todas as entidades, e o [ADR-008 — Retenção e integridade da auditoria](../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md) define a auditoria; falta definir se o histórico da tela é a auditoria ou um registro próprio | Aberto |

## 7. Feature Specs

As Feature Specs foram rascunhadas em 2026-10-02 para todas as funcionalidades, agrupadas por entidade. Em 2026-10-06, a FEAT-USER-012, a FEAT-USER-013, a FEAT-USER-014 e a FEAT-AUTH-009 substituíram a FEAT-USER-001, a FEAT-USER-002 e a FEAT-USER-003, pelo cadastro por convite (TASK-DOC-041). O recorte de cada funcionalidade está na seção 3.

| Identificador | Título | Módulo |
| --- | --- | --- |
| [FEAT-ORG-001](../../03-modulos/estrutura-organizacional/features/feat-org-001-cadastro-e-manutencao-de-propriedades.md) | Cadastro e manutenção de propriedades | Estrutura Organizacional |
| [FEAT-ORG-002](../../03-modulos/estrutura-organizacional/features/feat-org-002-vinculo-de-setores-a-propriedade.md) | Vínculo de setores à propriedade | Estrutura Organizacional |
| [FEAT-ORG-003](../../03-modulos/estrutura-organizacional/features/feat-org-003-cadastro-e-manutencao-de-setores.md) | Cadastro e manutenção de setores e relatório do setor | Estrutura Organizacional |
| [FEAT-ORG-004](../../03-modulos/estrutura-organizacional/features/feat-org-004-vinculo-de-cargos-ao-setor.md) | Vínculo de cargos ao setor | Estrutura Organizacional |
| [FEAT-ORG-005](../../03-modulos/estrutura-organizacional/features/feat-org-005-catalogo-de-cargos.md) | Catálogo de cargos e colaboradores do cargo | Estrutura Organizacional |
| [FEAT-ORG-006](../../03-modulos/estrutura-organizacional/features/feat-org-006-historico-da-estrutura-organizacional.md) | Histórico de propriedades, setores e cargos | Estrutura Organizacional |
| [FEAT-ORG-007](../../03-modulos/estrutura-organizacional/features/feat-org-007-busca-na-estrutura-organizacional.md) | Busca de propriedades, setores e cargos | Estrutura Organizacional |
| [FEAT-USER-001](../../03-modulos/usuarios/features/feat-user-001-pre-cadastro-de-usuario.md) | ~~Pré-cadastro de usuário~~ (obsoleta) | Usuários |
| [FEAT-USER-002](../../03-modulos/usuarios/features/feat-user-002-cadastro-de-usuario-com-documentos.md) | ~~Cadastro de usuário com documentos~~ (obsoleta) | Usuários |
| [FEAT-USER-003](../../03-modulos/usuarios/features/feat-user-003-link-de-acesso.md) | ~~Link de acesso para o novo usuário~~ (obsoleta) | Usuários |
| [FEAT-USER-004](../../03-modulos/usuarios/features/feat-user-004-consulta-e-edicao-de-usuarios.md) | Consulta e edição de usuários | Usuários |
| [FEAT-USER-005](../../03-modulos/usuarios/features/feat-user-005-transferencia-de-usuario.md) | Transferência de usuário | Usuários |
| [FEAT-USER-006](../../03-modulos/usuarios/features/feat-user-006-inativacao-de-usuario.md) | Inativação de usuário com motivo e lista restritiva | Usuários |
| [FEAT-USER-007](../../03-modulos/usuarios/features/feat-user-007-historico-de-usuarios-e-perfis.md) | Histórico de usuários e perfis | Usuários |
| [FEAT-USER-008](../../03-modulos/usuarios/features/feat-user-008-busca-de-usuarios-e-perfis.md) | Busca de usuários e perfis | Usuários |
| [FEAT-USER-009](../../03-modulos/usuarios/features/feat-user-009-gestao-de-perfis.md) | Gestão de perfis de acesso | Usuários |
| [FEAT-USER-010](../../03-modulos/usuarios/features/feat-user-010-vinculo-de-permissoes-ao-perfil.md) | Vínculo de permissões ao perfil | Usuários |
| [FEAT-USER-011](../../03-modulos/usuarios/features/feat-user-011-vinculo-de-perfil-ao-usuario.md) | Vínculo de perfil ao usuário | Usuários |
| [FEAT-USER-012](../../03-modulos/usuarios/features/feat-user-012-convite-de-funcionario.md) | Convite de funcionário | Usuários |
| [FEAT-USER-013](../../03-modulos/usuarios/features/feat-user-013-autocadastro-no-primeiro-acesso.md) | Autocadastro no primeiro acesso | Usuários |
| [FEAT-USER-014](../../03-modulos/usuarios/features/feat-user-014-dados-do-proprio-perfil.md) | Dados do próprio perfil | Usuários |
| [FEAT-AUTH-009](../../03-modulos/autenticacao-e-acessos/features/feat-auth-009-primeiro-acesso-com-senha-temporaria.md) | Primeiro acesso com senha temporária | Autenticação e Acessos |
| [FEAT-ARQ-001](../../03-modulos/arquivos/features/feat-arq-001-envio-de-arquivo.md) | Envio de arquivo com detalhes | Arquivos |
| [FEAT-ARQ-002](../../03-modulos/arquivos/features/feat-arq-002-pre-visualizacao-de-arquivo.md) | Pré-visualização de arquivo | Arquivos |
| [FEAT-ARQ-003](../../03-modulos/arquivos/features/feat-arq-003-alteracao-e-exclusao-de-arquivo.md) | Alteração e exclusão de arquivo | Arquivos |
| [FEAT-ARQ-004](../../03-modulos/arquivos/features/feat-arq-004-organizacao-em-pastas-e-etiquetas.md) | Organização em pastas e etiquetas | Arquivos |
| [FEAT-ARQ-005](../../03-modulos/arquivos/features/feat-arq-005-permissoes-de-visualizacao.md) | Permissões de visualização de pastas e arquivos | Arquivos |
| [FEAT-ARQ-006](../../03-modulos/arquivos/features/feat-arq-006-historico-do-arquivo.md) | Histórico do arquivo | Arquivos |
| [FEAT-ARQ-007](../../03-modulos/arquivos/features/feat-arq-007-busca-de-arquivos.md) | Busca de arquivos | Arquivos |

## 8. Validação do recorte

O recorte da seção 3 foi validado pelo solicitante, Eduardo Kipper, em 2026-10-07.

Em 2026-10-22, Eduardo Kipper antecipou a transferência de usuários (seção 3.1, item 7) de `posterior` para `entrega de 23/10`, para destravar os testes sem mocks. A decisão está registrada também na Especificação de UX/UI de Usuários e na de Estrutura Organizacional.

## 9. Pendências

> **PENDENTE:** definir como os usuários cadastrados no MVP recebem acesso, já que só existe o perfil `admin` e o vínculo de perfil ao usuário, seção 3.3, item 9, ficou para depois.

> **PENDENTE:** definir os tipos e o tamanho dos documentos que o usuário anexa ao próprio perfil, seção 3.3, item 14, já que as decisões aprovadas do Serviço de Arquivos cobrem só fotos (`INV-001`).

## Referências

- [TASK-DOC-032 — Definir as funcionalidades de Usuários, Estrutura Organizacional e Arquivos, incluindo a busca](../../09-tasks/documentacao/task-doc-032-definir-funcionalidades-de-usuarios-estrutura-e-arquivos.md)
- [Mapa do Módulo — Gestão de Cadastros, Acessos e Arquivos](../../05-experiencia-do-usuario/sitemap/mapa-do-modulo-gestao-de-cadastros-acessos-e-arquivos.md) (status: em revisão)
- [Inventário de anotações da TASK-DOC-027](../../09-tasks/documentacao/inventario-task-doc-027.md), item `INV-001`
- ADRs citados nas tabelas: [ADR-003](../../02-arquitetura/adrs/ADR-003-armazenamento-de-arquivos-no-amazon-s3.md), [ADR-007](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md), [ADR-013](../../02-arquitetura/adrs/ADR-013-identidade-e-papeis-na-autenticacao.md), [ADR-015](../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md), [ADR-016](../../02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md), [ADR-018](../../02-arquitetura/adrs/ADR-018-exportacao-csv-direta-localizada.md) e [ADR-020](../../02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md)
