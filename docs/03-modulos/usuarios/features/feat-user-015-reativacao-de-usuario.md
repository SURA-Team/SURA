---
tipo: feature
status: aprovado
identificador: FEAT-USER-015
modulo: usuarios
area: produto
atualizado_em: 2026-11-12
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

- Colaborador com a permissão de reativação. O nome da permissão, o alcance e as travas estão pendentes.
- Serviço de Usuários, que executa a reativação, conforme o [ADR-016 — Mutações de colaboradores no Serviço de Usuários](../../../02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md).

## Pré-condições

- O colaborador está autenticado e tem a permissão de reativação.
- O usuário está inativo, conforme a [FEAT-USER-006 — Inativação de usuário com motivo e lista restritiva](feat-user-006-inativacao-de-usuario.md).

## Fluxo principal

1. O colaborador abre o usuário inativo e escolhe reativá-lo.
2. O colaborador informa o novo vínculo oficial: propriedade, setor e cargo.
3. O colaborador confirma.
4. O sistema reativa o usuário com o novo vínculo, sem restaurar o vínculo nem as responsabilidades anteriores.
5. A reativação fica registrada no histórico do usuário, com a situação anterior e a nova.

## Fluxos alternativos e exceções

| Situação | Resultado esperado |
| --- | --- |
| Convite para o e-mail de um usuário inativo | O convite é recusado, e quem convidou é orientado a reativar o usuário (FEAT-USER-012 e `RN-AUTH-02`) |
| Usuário que não está inativo | A reativação é recusada, e nada é alterado |
| Novo vínculo ausente ou inválido | A reativação é recusada, e o usuário continua inativo |
| Colaborador sem a permissão de reativação | A reativação não é oferecida; se for enviada, é recusada |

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
| Situação depois | PENDENTE: depende de como o usuário recupera o acesso |
| Vínculo oficial | Novo, informado na reativação |
| Responsabilidades | Nenhuma restaurada; novas atribuições são feitas de forma explícita |

## Critérios de aceite

- [ ] Dado um usuário inativo, quando ele é reativado com um novo vínculo válido, então deixa de estar inativo e passa a ter só o novo vínculo oficial.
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
- [Contrato OpenAPI de Usuários](../../../04-contratos/openapi/usuarios.openapi.yaml), operações `inviteUser` e `inactivateUser`
- [Especificação de UX/UI — Usuários](../../../05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-usuarios.md), seção 5.3
- [TASK-DOC-072 — Decidir a edição de usuário por terceiros e a reativação](../../../09-tasks/documentacao/task-doc-072-decidir-a-edicao-e-a-reativacao-de-usuario.md)

## Pendências

> **PENDENTE:** a DOC-072 decidiu que a reativação entra no MVP, mas não definiu: a situação em que o usuário volta e como recupera o acesso (com a senha anterior ou com uma nova senha temporária, conforme o ADR-026); quem pode reativar, com qual permissão, alcance e travas do ADR-030; como os perfis do usuário são definidos, por exemplo pelos perfis do novo cargo; e se a lista restritiva da FEAT-USER-006 impede a reativação. Sem isso, a operação não pode ser descrita no contrato. A decisão de mão única que completa a DOC-072 precisa ser registrada na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes). Decide: Eduardo Kipper.

> **PENDENTE:** o ponto de entrada, as telas e os textos da reativação, que não têm frame. Decisão de tela a registrar na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes). Decide: Bianca Volpato.
