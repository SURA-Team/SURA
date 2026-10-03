---
tipo: task
status: rascunho
identificador: TASK-USER-005
execucao:
modulo: usuarios
area: backend
atualizado_em: 2026-10-03
aprovado_por:
aprovado_em:
tags:
  - tipo/task
  - status/rascunho
  - area/backend
  - modulo/usuarios
---

# TASK-USER-005 — Implementar o cadastro de usuário com vínculo oficial e documentos

## Objetivo

Implementar no Serviço de Usuários o cadastro de usuário com dados cadastrais, vínculo oficial e documentos, conforme a FEAT-USER-002.

## Contexto

Categoria: backend. Módulo: Usuários.

A [FEAT-USER-002 — Cadastro de usuário com documentos](../../03-modulos/usuarios/features/feat-user-002-cadastro-de-usuario-com-documentos.md) tem recorte `entrega de 23/10`. A [TASK-USER-001](task-user-001-expor-consulta-de-usuario-para-a-auth-api.md) cria o serviço com as consultas da Auth API. O pré-cadastro tem recorte `posterior`, então nesta entrega o cadastro é feito diretamente. A operação entra no contrato pela [TASK-DOC-039](../documentacao/task-doc-039-completar-contrato-de-usuarios-para-as-features.md).

A entrega de 23/10 é no ambiente local; Estrutura Organizacional e Arquivos podem ser consumidos pelo mock de dependência do [ADR-021](../../02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md).

## Repositório e branch

- **Repositório:** PENDENTE
- **Branch de trabalho:** `feature/task-user-005-cadastro-de-usuario`
- **Branch base:** PENDENTE

## O que deve ser feito (escopo)

- Implementar o cadastro de usuário definido pela TASK-DOC-039;
- exigir o vínculo oficial completo: uma propriedade, um setor e um cargo;
- validar em Estrutura Organizacional que o setor está ativo na propriedade e que o cargo está ativo e pertence ao setor;
- guardar os identificadores dos documentos enviados ao Serviço de Arquivos, conforme o [ADR-015](../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md);
- emitir evento de auditoria no cadastro, conforme o [ADR-008](../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md);
- verificar a permissão por meio da Auth API.

## O que não deve ser feito (fora do escopo)

- Pré-cadastro, link de acesso e edição, cujo recorte é `posterior`;
- credencial do usuário, que pertence à Auth API, conforme o [ADR-025](../../02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md);
- vínculo de perfil, cujo recorte é `posterior`.

## Regras e referências

- [FEAT-USER-002 — Cadastro de usuário com documentos](../../03-modulos/usuarios/features/feat-user-002-cadastro-de-usuario-com-documentos.md);
- [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md), `RB-GCA-097` a `RB-GCA-099-D`, `RB-GCA-105` a `RB-GCA-105-F` e `RB-GCA-107` a `RB-GCA-107-G` (status: em revisão);
- [ADR-001 — Persistência por microsserviço](../../02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md), ADR-008, ADR-015, ADR-021 e ADR-025.

## Requisitos técnicos

- O Serviço de Usuários não recebe nem guarda senha, conforme o ADR-025;
- o gestor não é campo do cadastro: é derivado da estrutura, conforme `RB-GCA-105`;
- as consultas a Estrutura Organizacional seguem a seção 5.4 do [HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md#54-comunicação-entre-serviços);
- as respostas de erro seguem o catálogo do [ADR-019](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md).

## Dependências

Bloqueada por:

- [TASK-DOC-039 — Completar o contrato de Usuários para as features da entrega de 23/10](../documentacao/task-doc-039-completar-contrato-de-usuarios-para-as-features.md);
- [TASK-USER-001 — Expor a consulta de usuário para a Auth API](task-user-001-expor-consulta-de-usuario-para-a-auth-api.md), que cria o serviço.

Desbloqueia: [TASK-USER-008](../frontend/task-user-008-telas-de-usuarios.md).

## Critérios de aceite

- [ ] Um cadastro com vínculo completo e compatível cria o usuário.
- [ ] Um cadastro sem propriedade, setor ou cargo retorna HTTP 400 com `VALIDATION_ERROR`.
- [ ] Um cadastro com setor não ativo na propriedade ou com cargo de outro setor é recusado.
- [ ] Um cadastro com campo de senha ou de gestor retorna HTTP 400.
- [ ] Os documentos informados ficam vinculados ao usuário e aparecem no detalhe.
- [ ] O cadastro gera evento de auditoria.
- [ ] Com Estrutura Organizacional indisponível, o cadastro não é concluído e retorna HTTP 503 com `SERVICE_UNAVAILABLE`.

## Pendências

> **PENDENTE:** definir o repositório e a branch base. O Serviço de Usuários ainda não existe no repositório de backend.

> **PENDENTE:** definir os dados cadastrais e quais são obrigatórios, e o critério para o usuário nascer ativo ou pendente. A pendência está na FEAT-USER-002.

> **PENDENTE:** definir a lista de documentos, os tipos e o tamanho, e se o cadastro aceita documentos ainda em verificação. Item `INV-001` do [Inventário de anotações da TASK-DOC-027](../documentacao/inventario-task-doc-027.md).
