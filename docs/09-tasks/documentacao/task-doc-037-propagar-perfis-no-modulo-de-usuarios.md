---
tipo: task
status: aprovado
identificador: TASK-DOC-037
execucao:
modulo:
  - autenticacao-e-acessos
  - usuarios
  - estrutura-organizacional
area: documentacao
atualizado_em: 2026-10-02
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-02
tags:
  - tipo/task
  - status/aprovado
  - area/documentacao
  - modulo/autenticacao-e-acessos
  - modulo/usuarios
  - modulo/estrutura-organizacional
---

# TASK-DOC-037 — Registrar no acervo o que as revisões do ADR-007 e do ADR-013 alteram

## Objetivo

Atualizar HLDs, Overview, regras, Feature Spec, contrato, matriz e índice que ainda atribuem papéis e permissões a Estrutura Organizacional ou fixam a enumeração de sete papéis, de modo que o acervo reflita as revisões de 2026-10-02 do ADR-007 e do ADR-013.

## Contexto

Categoria: documentação. Módulos: Autenticação e Acessos, Usuários e Estrutura Organizacional.

Em 2026-10-02, Eduardo Kipper revisou duas decisões:

- o [ADR-007 — Modelo de autorização](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md) passou perfis, vínculos entre perfil e permissão e vínculos entre usuário e perfil ao Serviço de Usuários, no braço de Perfis e Permissões. Cada serviço passou a declarar e registrar as próprias permissões, e Estrutura Organizacional ficou apenas com a resolução de `managementChain`;
- o [ADR-013 — Identidade e papéis na autenticação](../../02-arquitetura/adrs/ADR-013-identidade-e-papeis-na-autenticacao.md) trocou a enumeração fechada de sete papéis por códigos de perfil em lista aberta, com `admin` garantido desde a instalação.

As Tasks afetadas recebem novas versões próprias. Esta Task cobre os demais documentos. Parte deles é resultado da [TASK-DOC-017](task-doc-017-atualizar-contrato-openapi-autenticacao.md) e da [TASK-DOC-019](task-doc-019-corrigir-hlds-conforme-adr-005-e-adr-007.md), já concluídas, que não são reabertas.

## Repositório e branch

- **Repositório:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `docs/perfis-e-permissoes-no-modulo-de-usuarios`
- **Branch base:** `main`

## O que deve ser feito (escopo)

Nos documentos aprovados, por nova versão em `rascunhos/`:

- [HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md), seção 5.3: tirar de Estrutura Organizacional a propriedade de papéis, permissões e vínculos de acesso, e atribuí-la ao Serviço de Usuários;
- [HLD do módulo de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/hld-do-modulo.md): substituir Estrutura Organizacional pelo Serviço de Usuários como fonte de papéis e permissões, e trocar a lista dos sete códigos pela lista aberta de códigos de perfil;
- [Overview de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/README.md): atualizar a tabela de conceitos e o parágrafo sobre o ADR-007;
- [Regras de negócio de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/regras-de-negocio.md): trocar a lista dos sete papéis pela lista aberta, sem alterar a `RN-AUTH-12`;
- [FEAT-AUTH-005 — Identidade do usuário autenticado](../../03-modulos/autenticacao-e-acessos/features/feat-auth-005-identidade-do-usuario-autenticado.md): remover a pendência de validar papéis contra a enumeração fechada;
- [Contrato OpenAPI de Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml): remover o `enum` de `roles` no esquema `User` e atualizar a descrição do campo.

Nos documentos em revisão, por edição no lugar:

- [Matriz de permissões de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/matriz-de-permissoes.md): registrar em nota que os perfis das colunas não são uma lista fechada e que perfis são cadastrados no Serviço de Usuários;
- [Tasks do SURA](../README.md): atualizar os títulos da TASK-AUTH-018 e da TASK-DOC-031, registrar a TASK-ORG-007 como obsoleta e corrigir as cadeias de dependência de contratos e de autorização.

## O que não deve ser feito (fora do escopo)

- Alterar o contexto do ADR-005, do ADR-009 e do ADR-021, que registram a situação no momento de cada decisão e não alteram o que eles decidiram;
- alterar o [Inventário de anotações da TASK-DOC-027](inventario-task-doc-027.md), que é registro histórico;
- alterar as Tasks afetadas, que recebem novas versões próprias;
- escrever o contrato do Serviço de Usuários, tratado na [TASK-DOC-030](task-doc-030-elaborar-contrato-openapi-de-usuarios.md) e na [TASK-DOC-031](task-doc-031-registrar-papeis-e-permissoes-no-contrato-de-estrutura.md);
- reabrir a TASK-DOC-017 ou a TASK-DOC-019.

## Regras e referências

- [ADR-007 — Modelo de autorização](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md), revisão de 2026-10-02;
- [ADR-013 — Identidade e papéis na autenticação](../../02-arquitetura/adrs/ADR-013-identidade-e-papeis-na-autenticacao.md), revisão de 2026-10-02;
- [ADR-025 — Dados de usuário na autenticação](../../02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md);
- [Fluxo de alteração do acervo](../../00-governanca/fluxo-de-alteracao-do-acervo.md);
- [Convenções do vault Obsidian](../../00-governanca/convencoes-do-vault-obsidian.md), seção 7.

## Dependências

Bloqueada por: aprovação das revisões de 2026-10-02 do ADR-007 e do ADR-013.

Desbloqueia: nenhuma Task existente.

## Entregáveis

Novas versões dos documentos aprovados listados no escopo, em `rascunhos/`, espelhando o caminho de destino, e as edições no lugar da matriz de permissões e do índice das Tasks.

## Critérios de aceite

- [ ] A seção 5.3 do HLD geral atribui papéis, permissões e vínculos de acesso ao Serviço de Usuários, e não a Estrutura Organizacional.
- [ ] Nenhum documento do escopo afirma que Estrutura Organizacional é proprietária de papel ou permissão.
- [ ] Nenhum documento do escopo lista os sete códigos de papel como vocabulário fechado.
- [ ] O esquema `User` do contrato de Autenticação e Acessos não tem `enum` em `roles`, e os exemplos continuam válidos.
- [ ] O contrato de Autenticação e Acessos passa em `npx @redocly/cli lint`.
- [ ] A `RN-AUTH-12` permanece inalterada.
- [ ] O índice das Tasks mostra a TASK-ORG-007 como obsoleta e os títulos revisados da TASK-AUTH-018 e da TASK-DOC-031.
- [ ] Todos os links relativos alterados apontam para arquivos existentes.
- [ ] Nenhum documento fora do escopo foi alterado.

## Pendências

Nenhuma.
