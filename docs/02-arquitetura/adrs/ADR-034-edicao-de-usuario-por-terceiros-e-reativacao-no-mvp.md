---
tipo: adr
status: aprovado
identificador: ADR-034
decisao: aceito
modulo: usuarios
area: arquitetura
atualizado_em: 2026-12-09
tags:
  - tipo/adr
  - status/aprovado
  - decisao/aceito
  - modulo/usuarios
  - area/arquitetura
---

# ADR-034 — Edição de usuário por terceiros e reativação no MVP

| Campo | Valor |
| --- | --- |
| Status | Aceito |
| Data | 2026-11-06 |
| Decisores | Eduardo Kipper |
| Decisão no Suricato | DOC-072 — "Edição de usuário por terceiros e reativação", na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes), de mão única, com confirmação antecipada por Eduardo Kipper em 2026-11-06 |
| Revisão | Em 2026-12-09, o [ADR-055 — Mascaramento de dados pessoais em Usuários](ADR-055-mascaramento-de-dados-pessoais-em-usuarios.md) define o campo e o formato do CPF mascarado do item 2 e estende a máscara ao e-mail e ao telefone (`DEC-072` q5), e o [ADR-056 — Reativação de usuário](ADR-056-reativacao-de-usuario.md) define a operação, o acesso e a permissão da reativação do item 3. As pendências das Consequências sobre a máscara e a reativação ficam resolvidas por eles |

## Contexto

A revisão de telas de 2026-10-28 desenhou a edição dos dados de outro usuário (frames USR 05, 05.1 e 07.2) e um caminho para reativar usuário (USR 02.10). Nenhuma das duas tinha decisão nem operação no [Contrato OpenAPI de Usuários](../../04-contratos/openapi/usuarios.openapi.yaml):

- a [FEAT-USER-004](../../03-modulos/usuarios/features/feat-user-004-consulta-e-edicao-de-usuarios.md) previa a edição sem dizer quais campos nem quem edita;
- a [Especificação de UX/UI — Usuários](../../05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-usuarios.md) deixava a edição no recorte `posterior`;
- a [FEAT-USER-012](../../03-modulos/usuarios/features/feat-user-012-convite-de-funcionario.md) e a `RN-AUTH-02` mandavam reativar o usuário inativo "pelo fluxo próprio", que não existia.

A edição envolve dados pessoais (CPF, e-mail e data de admissão), o e-mail que é identificador de acesso ([ADR-025](ADR-025-dados-de-usuario-na-autenticacao.md)) e uma permissão nova. A reativação devolve acesso. Por isso a decisão é de mão única, conforme o ADR-032. O levantamento está na [TASK-DOC-072](../../09-tasks/documentacao/task-doc-072-decidir-a-edicao-e-a-reativacao-de-usuario.md).

## Decisão

1. **No MVP, nenhum usuário edita os dados de outro.** Cada pessoa altera os próprios dados pelo perfil ([FEAT-USER-014](../../03-modulos/usuarios/features/feat-user-014-dados-do-proprio-perfil.md)). Não há operação, permissão nem regra de correção de CPF, data de admissão ou e-mail por terceiros.
2. **O CPF de outro usuário aparece mascarado para quem não tem a permissão de dados pessoais** (`users.personalData.read`). Quem tem a permissão vê o CPF completo.
3. **A reativação de usuário inativo entra no MVP**, especificada na [FEAT-USER-015 — Reativação de usuário](../../03-modulos/usuarios/features/feat-user-015-reativacao-de-usuario.md), sob as `RN-USER-86`, `RN-USER-87` e `RN-ORG-112`.

## Consequências

- A FEAT-USER-004 deixa de ter fluxo e critérios de edição, e o detalhe do usuário não oferece "Editar". Os frames USR 05, 05.1 e 07.2 ficam fora do MVP, e "Transferir usuário" continua no detalhe.
- O contrato muda o comportamento do CPF em `getUser` e `listUsers`: hoje ele é omitido para quem não tem `users.personalData.read`. O formato da máscara, o campo da resposta e a avaliação de LGPD ainda dependem de decisão; até lá, o contrato continua omitindo o CPF.
- O contrato ganha a operação de reativação, com permissão, erros e evento de auditoria. Ela depende de uma decisão ainda pendente: situação de volta, acesso, quem reativa, perfis e lista restritiva.
- Tasks afetadas:
  - a [TASK-USER-027](../../09-tasks/frontend/task-user-027-implementar-a-edicao-do-usuario.md) perde o objeto;
  - a [TASK-USER-031](../../09-tasks/backend/task-user-031-edicao-e-reativacao-de-usuario.md) e a [TASK-USER-038](../../09-tasks/frontend/task-user-038-integrar-a-edicao-e-a-reativacao-de-usuario.md) ficam só com a reativação;
  - a [TASK-USER-026](../../09-tasks/frontend/task-user-026-atualizar-o-detalhe-do-usuario.md) perde o botão "Editar usuário".

## Alternativas consideradas

- **Edição de terceiros no MVP:** cada campo exigiria regra própria de permissão, auditoria e LGPD, e o e-mail, sincronização com a Auth API. Foi descartada pelo motivo registrado na DOC-072: os dados são editados pelo próprio usuário, na tela de perfil.
- **Reativação no recorte `posterior`:** era o recorte da TASK-USER-002 e da TASK-USER-007. A DOC-072 não registra o motivo da escolha. Pelas fontes, sem a reativação, o e-mail de um usuário inativo ficaria sem caminho de volta, porque o convite o recusa.

## Referências

- DOC-072 na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes)
- [TASK-DOC-072 — Decidir a edição de usuário por terceiros e a reativação](../../09-tasks/documentacao/task-doc-072-decidir-a-edicao-e-a-reativacao-de-usuario.md)
- [ADR-016 — Mutações de colaboradores no Serviço de Usuários](ADR-016-mutacoes-colaboradores-servico-usuarios.md)
- [ADR-025 — Dados de usuário na autenticação](ADR-025-dados-de-usuario-na-autenticacao.md)
