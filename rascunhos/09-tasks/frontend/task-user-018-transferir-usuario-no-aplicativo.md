---
tipo: task
status: rascunho
identificador: TASK-USER-018
modulo: usuarios
area: frontend
atualizado_em: 2026-10-23
aprovado_por:
aprovado_em:
tags:
  - tipo/task
  - status/rascunho
  - area/frontend
  - modulo/usuarios
---

# TASK-USER-018 — Transferir usuário no aplicativo

## Objetivo

Oferecer no detalhe do usuário a ação de transferi-lo para outra propriedade, setor e cargo, chamando `transferUser`, conforme a especificação da TASK-UX-019.

## Contexto

Categoria: frontend. Módulo: Usuários.

No teste de 2026-10-22, a tela do usuário só oferecia "Inativar": não há como mudar a propriedade, o setor ou o cargo de quem já tem vínculo. O vínculo oficial nasce no convite e só muda pela transferência ([FEAT-USER-005 — Transferência de usuário](../../../docs/03-modulos/usuarios/features/feat-user-005-transferencia-de-usuario.md)). O backend entra pela [TASK-USER-017](../backend/task-user-017-transferir-usuario.md), e o comportamento da tela, pela [TASK-UX-019](../ux-ui/task-ux-019-especificar-a-transferencia-de-usuario.md). As duas dependem da decisão de antecipar o recorte da transferência, hoje `posterior`.

## Repositório e branch

- **Repositório:** [`SURA-Team/sura-app`](https://github.com/SURA-Team/sura-app)
- **Branch de trabalho:** `feature/task-user-018-transferir-usuario`
- **Branch base:** `dev`
- **Responsável:** PENDENTE

## Escopo

- Acrescentar `transferUser` ao serviço de usuários, nas implementações real e mock, escolhidas por `selectServiceImplementation`;
- no detalhe do usuário (`src/app/users/[id]`), oferecer a transferência a quem tem `users.users.transfer`, com a escolha do destino, a sugestão dos perfis do cargo de destino (`getJobTitleRoles`) quando o cargo muda, confirmação, sucesso e erros, como a TASK-UX-019 especificar;
- reaproveitar as opções de propriedade, setor e cargo que o convite já monta;
- atualizar o detalhe e a lista depois da transferência.

## Fora do escopo

- O backend e a especificação, nas Tasks citadas no contexto;
- a transferência com aceite pelo destino e a troca de cargo no mesmo setor, ainda sem definição no contrato.

## Regras e referências

- [Especificação de UX/UI — Usuários](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-usuarios.md), seção de transferência acrescentada pela TASK-UX-019;
- [Contrato OpenAPI — Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml), `transferUser` e `getJobTitleRoles`;
- [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](../../../docs/02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md);
- [TASK-USER-008](../../../docs/09-tasks/frontend/task-user-008-telas-de-usuarios.md) e [TASK-USER-013](../../../docs/09-tasks/frontend/task-user-013-consumir-user-api-real-no-aplicativo.md), que entregaram o detalhe e o convite.

## Requisitos técnicos

- Telas e componentes usam a fachada do serviço, sem escolher entre mock e API;
- quando o cargo muda, `roles` vai preenchido com a lista confirmada, sem o `admin`; sem mudança de cargo, `roles` não é enviado.

## Critérios de aceite

- [ ] Quem tem `users.users.transfer` vê a ação de transferir no detalhe de um usuário ativo; quem não tem não vê.
- [ ] Uma transferência confirmada mostra o novo vínculo no detalhe, e o usuário aparece no setor de destino no resumo da propriedade.
- [ ] Ao trocar de cargo, os perfis do cargo de destino aparecem sugeridos e podem ser ajustados antes da confirmação.
- [ ] Os erros do contrato (`VALIDATION_ERROR`, `FORBIDDEN`, `USER_WITHOUT_ROLES`, `USER_ALREADY_INACTIVE` e `SERVICE_UNAVAILABLE`) aparecem com os textos da especificação, e nenhum é mostrado como falha de conexão.
- [ ] Com mocks e sem mocks, o fluxo funciona; os testes automatizados cobrem sucesso, troca de cargo com perfis e recusa por permissão.

## Pendências

> **PENDENTE:** depende da decisão de antecipar o recorte da transferência e da especificação da TASK-UX-019.
