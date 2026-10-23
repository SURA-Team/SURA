---
tipo: task
status: aprovado
identificador: TASK-UX-019
execucao: concluida
modulo: usuarios
area: ux-ui
atualizado_em: 2026-10-23
aprovado_por: Bianca Volpato
aprovado_em: 2026-10-23
tags:
  - tipo/task
  - status/aprovado
  - area/ux-ui
  - modulo/usuarios
  - execucao/concluida
---

# TASK-UX-019 — Especificar a transferência de usuário

## Objetivo

Acrescentar à [Especificação de UX/UI — Usuários](../../05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-usuarios.md) o fluxo de transferência de um usuário para outra propriedade, setor e cargo, para que o aplicativo ofereça a ação que hoje não existe.

## Contexto

Categoria: UX/UI. Módulo: Usuários.

No teste manual de 2026-10-22, a equipe registrou que "na tela de usuário não tem nada como transferir um funcionário de propriedade ou de setor" e que não há como colocar um usuário num setor de uma propriedade fora do convite. A [FEAT-USER-005 — Transferência de usuário](../../03-modulos/usuarios/features/feat-user-005-transferencia-de-usuario.md) está aprovada, e o contrato de Usuários define `transferUser`, mas a Especificação de UX/UI de Usuários deixa "edição, transferência, histórico e perfis" fora do escopo, com recorte `posterior`. O [Mapa do módulo](../../05-experiencia-do-usuario/sitemap/mapa-do-modulo-gestao-de-cadastros-acessos-e-arquivos.md) já lista "Transferir usuário", com a permissão `users.users.transfer`.

O backend entra pela [TASK-USER-017](../backend/task-user-017-transferir-usuario.md).

## Repositório e branch

- **Repositório:** [`SURA-Team/docs-sura`](https://github.com/SURA-Team/docs-sura)
- **Branch de trabalho:** `ux/task-ux-019-transferencia-de-usuario`
- **Branch base:** `main`
- **Responsável:** PENDENTE

## Escopo

- Seção de transferência na Especificação de UX/UI de Usuários: onde a ação aparece (detalhe do usuário), escolha de propriedade, setor e cargo de destino com as opções válidas, sugestão dos perfis do cargo de destino quando o cargo muda (`getJobTitleRoles`), confirmação, sucesso, erros e estados do contrato e permissão;
- mover a transferência do "Fora do escopo" para o escopo, registrando a decisão de recorte;
- textos novos nas mensagens de Usuários, no documento de conteúdo que a especificação já usa;
- frames que faltam desenhar.

## Fora do escopo

- A transferência com aceite pelo destino e a troca de cargo no mesmo setor, ainda sem definição no contrato;
- propriedades visuais, que ficam no Figma e no Design System;
- a implementação no aplicativo, na [TASK-USER-018](../frontend/task-user-018-transferir-usuario-no-aplicativo.md).

## Dependências e entregáveis

- Depende da decisão de antecipar o recorte da transferência;
- entrega a especificação atualizada, com critérios de validação dos casos novos.

## Regras e referências

- [FEAT-USER-005 — Transferência de usuário](../../03-modulos/usuarios/features/feat-user-005-transferencia-de-usuario.md);
- [Contrato OpenAPI — Usuários](../../04-contratos/openapi/usuarios.openapi.yaml), `transferUser` e `getJobTitleRoles`;
- [ADR-016 — Mutações de colaboradores no Serviço de Usuários](../../02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md) e [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](../../02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md);
- [Especificação de UX/UI — Usuários](../../05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-usuarios.md), convite (escolha de propriedade, setor e cargo), como referência de comportamento.

## Critérios de aceite

- [x] A especificação tem a seção de transferência, com ponto de entrada, escolha do destino, perfis, confirmação, sucesso, erros do contrato e permissão.
- [x] A seção diz que só aparecem como destino as combinações válidas de propriedade, setor e cargo, e que o cargo de destino respeita o alcance da permissão.
- [x] Quando o cargo muda, a seção descreve a sugestão dos perfis do cargo de destino e a confirmação ou ajuste por quem transfere, sem o `admin`.
- [x] O "Fora do escopo" da especificação não lista mais a transferência, e a decisão de recorte está registrada com nome e data.
- [x] Os textos novos estão no documento de mensagens de Usuários.

## Pendências

> **PENDENTE — recorte:** a transferência tem recorte `posterior`. Antecipá-la para o MVP é decisão de Produto e precisa ser registrada antes desta especificação.
