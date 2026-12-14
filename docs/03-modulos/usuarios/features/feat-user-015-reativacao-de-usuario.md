---
tipo: feature
status: aprovado
identificador: FEAT-USER-015
modulo: usuarios
area: produto
atualizado_em: 2026-12-14
tags:
  - tipo/feature
  - status/aprovado
  - modulo/usuarios
  - area/produto
---

# FEAT-USER-015 — Reativação de usuário

## Objetivo

Devolver o acesso a um usuário inativo, com um novo vínculo oficial, sem restaurar o vínculo nem as responsabilidades encerradas na inativação.

A reativação entra no MVP pela decisão DOC-072 de Eduardo Kipper, de 2026-11-06, registrada na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes) e no [ADR-034 — Edição de usuário por terceiros e reativação no MVP](../../../02-arquitetura/adrs/ADR-034-edicao-de-usuario-por-terceiros-e-reativacao-no-mvp.md). É o "fluxo próprio" a que a [FEAT-USER-012 — Convite de funcionário](feat-user-012-convite-de-funcionario.md) e a `RN-AUTH-02` remetem: o e-mail de um usuário inativo não recebe novo convite.

## Atores

- Colaborador com a permissão `users.users.reactivate`, que não aceita escopo: quem a tem reativa qualquer usuário inativo, para qualquer cargo, em qualquer propriedade e setor ([ADR-056 — Reativação de usuário](../../../02-arquitetura/adrs/ADR-056-reativacao-de-usuario.md), item 6). Para abrir o detalhe do usuário inativo, precisa também de `users.users.read` sem escopo.
- Serviço de Usuários, que executa a reativação, conforme o [ADR-016 — Mutações de colaboradores no Serviço de Usuários](../../../02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md).
- Auth API, que apaga a senha anterior, revoga as sessões, emite a nova senha temporária e envia o e-mail da reativação (ADR-056, item 3).

## Pré-condições

- O colaborador está autenticado e tem `users.users.reactivate`.
- O usuário está inativo, conforme a [FEAT-USER-006 — Inativação de usuário com motivo e lista restritiva](feat-user-006-inativacao-de-usuario.md).

## Fluxo principal

1. O colaborador abre o usuário inativo e escolhe reativá-lo.
2. O colaborador informa o novo vínculo oficial: propriedade, setor e cargo.
3. O colaborador confirma.
4. O sistema reativa o usuário com o novo vínculo e os perfis do novo cargo, sem restaurar o vínculo, os perfis nem as responsabilidades anteriores. O perfil `admin` não volta pela reativação (ADR-056, item 7).
5. O usuário recebe por e-mail uma nova senha temporária, válida por 24 horas; a senha anterior deixa de valer, e as sessões são revogadas. No primeiro login, a troca de senha é obrigatória (ADR-056, itens 3 e 4). Quem foi inativado antes de concluir o autocadastro o conclui depois da troca.
6. A reativação fica registrada no histórico do usuário, com a situação anterior e a nova.

## Fluxos alternativos e exceções

| Situação | Resultado esperado |
| --- | --- |
| Convite para o e-mail de um usuário inativo | O convite é recusado, e quem convidou é orientado a reativar o usuário (FEAT-USER-012 e `RN-AUTH-02`) |
| Usuário que não está inativo | A reativação é recusada, e nada é alterado |
| Novo vínculo ausente ou inválido | A reativação é recusada, e o usuário continua inativo |
| Colaborador sem a permissão de reativação | A reativação não é oferecida; se for enviada, é recusada |
| A senha temporária ou o envio do e-mail falham | A reativação não é concluída, e o usuário continua inativo; a repetição do mesmo pedido é segura (ADR-056, item 2) |
| O reativado não usa a senha temporária em 24 horas | Recupera o acesso pela redefinição de senha do [ADR-014 — Recuperação de senha com código de seis dígitos](../../../02-arquitetura/adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md), sem nova reativação (ADR-056, item 5) |
| Usuário inativado antes de concluir o autocadastro | Volta com o cadastro pendente, e não ativo; depois de trocar a senha temporária, conclui o autocadastro da [FEAT-USER-013](feat-user-013-autocadastro-no-primeiro-acesso.md) e passa a ativo (ADR-056, item 2) |
| Usuário na lista restritiva | A lista restritiva ainda não existe e não impede a reativação no MVP; quando for definida, a regra é revista ([SPEC-016](../../../../specs/016-edicao-e-reativacao-de-usuario/spec.md), FR-013) |

## Regras relacionadas

As regras abaixo estão nas [Regras de negócio de Estrutura Organizacional](../../estrutura-organizacional/regras-de-negocio.md).

| Regra | Aplicação nesta feature |
| --- | --- |
| `RN-USER-86` | O vínculo anterior não é restaurado |
| `RN-USER-87` | A reativação exige novo vínculo válido, que pode coincidir com o anterior |
| `RN-ORG-112` | As responsabilidades encerradas na inativação não são restauradas |
| `RN-USER-88` a `RN-USER-95` | O novo vínculo segue as regras de compatibilidade do vínculo oficial |
| `RN-ORG-148` e `RN-ORG-150` | A reativação tem histórico, com valor anterior e novo |

## Estados e validações

| Elemento | Comportamento |
| --- | --- |
| Situação antes | Inativo |
| Situação depois | Ativo ou, para quem não concluiu o autocadastro, cadastro pendente (ADR-056, item 2); nos dois casos, com nova senha temporária e troca obrigatória no primeiro login (ADR-056, itens 3 a 5) |
| Vínculo oficial | Novo, informado na reativação |
| Perfis | Cópia dos perfis do novo cargo; o `admin` só volta por atribuição explícita (ADR-056, item 7) |
| Responsabilidades | Nenhuma restaurada; novas atribuições são feitas de forma explícita |

## Critérios de aceite

- [ ] Dado um usuário inativo, quando ele é reativado com um novo vínculo válido, então deixa de estar inativo e passa a ter só o novo vínculo oficial.
- [ ] Dado um usuário inativado antes de concluir o autocadastro, quando ele é reativado, então volta com o cadastro pendente e consegue concluí-lo depois de trocar a senha temporária.
- [ ] O vínculo e as responsabilidades encerrados na inativação não são restaurados.
- [ ] A reativação sem novo vínculo válido é recusada, e o usuário continua inativo.
- [ ] A reativação de um usuário que não está inativo é recusada, sem alterar nada.
- [ ] A reativação aparece no histórico do usuário, com a situação anterior e a nova.

## Referências

- [ADR-034 — Edição de usuário por terceiros e reativação no MVP](../../../02-arquitetura/adrs/ADR-034-edicao-de-usuario-por-terceiros-e-reativacao-no-mvp.md)
- [ADR-016 — Mutações de colaboradores no Serviço de Usuários](../../../02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md)
- [ADR-025 — Dados de usuário na autenticação](../../../02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md)
- [ADR-026 — Convite e credencial temporária](../../../02-arquitetura/adrs/ADR-026-convite-e-credencial-temporaria.md)
- [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](../../../02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md)
- [ADR-056 — Reativação de usuário](../../../02-arquitetura/adrs/ADR-056-reativacao-de-usuario.md)
- [Contrato OpenAPI de Usuários](../../../04-contratos/openapi/usuarios.openapi.yaml), operações `inviteUser`, `inactivateUser` e `reactivateUser`
- [Contrato OpenAPI de Autenticação e Acessos](../../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml), operações `issueTemporaryPassword` e `login`
- [SPEC-016 — Edição e reativação de usuário](../../../../specs/016-edicao-e-reativacao-de-usuario/spec.md)
- [Especificação de UX/UI — Usuários](../../../05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-usuarios.md), seção 5.3
- [TASK-DOC-072 — Decidir a edição de usuário por terceiros e a reativação](../../../09-tasks/documentacao/task-doc-072-decidir-a-edicao-e-a-reativacao-de-usuario.md)

## Pendências

As pendências da reativação — situação de volta, acesso, permissão, perfis e operação — foram resolvidas pelo [ADR-056 — Reativação de usuário](../../../02-arquitetura/adrs/ADR-056-reativacao-de-usuario.md), e a lista restritiva pela [SPEC-016](../../../../specs/016-edicao-e-reativacao-de-usuario/spec.md) (FR-013). O ponto de entrada, as telas e os textos estão na SPEC-016, com os frames USR 15.30, USR 15.38 e USR 16.04 a USR 16.16.
