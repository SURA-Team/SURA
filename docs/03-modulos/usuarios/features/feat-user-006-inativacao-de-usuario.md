---
tipo: feature
status: aprovado
identificador: FEAT-USER-006
modulo: usuarios
area: produto
atualizado_em: 2026-10-07
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-07
tags:
  - tipo/feature
  - status/aprovado
  - modulo/usuarios
  - area/produto
---

# FEAT-USER-006 — Inativação de usuário com motivo e lista restritiva

## Objetivo

Permitir inativar um usuário, informando o motivo, com efeito imediato no acesso, e incluir a pessoa em lista restritiva quando o motivo exigir.

## Atores

- Colaborador com a permissão correspondente, conforme o perfil configurado (ADR-007). Não existem perfis padrão além do `admin`, e o RH é um perfil como os demais, por decisão de Eduardo Kipper de 2026-10-06.
- Serviço de Usuários, que executa a inativação, conforme o [ADR-016](../../../02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md).
- Auth API, que revoga as sessões, conforme o [ADR-025](../../../02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md).

## Pré-condições

- O usuário está ativo.
- A inativação pode ser iniciada pela tela da propriedade, mas é executada pelo Serviço de Usuários.

## Fluxo principal

1. O colaborador escolhe inativar o usuário e informa o motivo.
2. O colaborador confirma.
3. O sistema encerra o vínculo oficial e as responsabilidades do usuário.
4. A Auth API revoga todas as sessões do usuário, e a inativação só é dada como concluída depois dessa confirmação.
5. Conforme o motivo, a pessoa é incluída na lista restritiva.
6. A inativação fica registrada no histórico, com o motivo.

## Fluxos alternativos e exceções

| Situação | Resultado esperado |
| --- | --- |
| Usuário é o último responsável de uma propriedade | A inativação é bloqueada |
| Auth API indisponível | A inativação não é dada como concluída e pode ser repetida com segurança |
| Motivo não informado | A inativação não é feita |

## Regras relacionadas

| Regra | Aplicação nesta feature |
| --- | --- |
| `RN-USER-82` a `RN-USER-84`, `RN-ORG-111` e `RN-USER-85` | Encerramento do vínculo e das responsabilidades, histórico com motivo e bloqueio pelo último responsável, conforme as [Regras de negócio de Estrutura Organizacional](../../estrutura-organizacional/regras-de-negocio.md) (status: em revisão) |
| `RN-USER-86` a `RN-USER-87` e `RN-ORG-112` | Reativação não restaura vínculo nem responsabilidades |
| ADR-005 e ADR-025 | Revogação imediata de todas as sessões, confirmada antes de concluir |
| `RN-AUTH-01` e `RN-AUTH-03` | Usuário inativo não faz login nem renova o acesso |

## Estados e validações

| Elemento | Comportamento |
| --- | --- |
| Situação | Inativo: sem acesso, com o registro mantido |
| Efeito no acesso | Imediato, sem esperar o vencimento do token |

## Critérios de aceite

- [ ] Um usuário inativado não consegue mais usar sessões abertas antes da inativação.
- [ ] Um usuário inativado não consegue fazer login.
- [ ] A inativação sem motivo não é feita.
- [ ] Com a Auth API indisponível, a inativação não aparece como concluída.
- [ ] A inativação do último responsável de uma propriedade é bloqueada.
- [ ] A inativação aparece no histórico do usuário, com o motivo.

## Referências

- [ADR-016 — Mutações de colaboradores no Serviço de Usuários](../../../02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md), operação de inativação
- [ADR-025 — Dados de usuário na autenticação](../../../02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md)
- [ADR-005 — Ciclo de vida dos tokens e sessões](../../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md)
- [TASK-USER-002 — Inativar usuário com revogação imediata](../../../09-tasks/backend/task-user-002-inativar-usuario-com-revogacao-imediata.md)

## Pendências

> **PENDENTE:** nenhuma fonte trata de lista restritiva. Precisam ser definidos o catálogo de motivos, quais motivos levam à lista e o efeito da lista, como impedir novo convite ou reativação. Um e-mail de usuário inativo não pode ser convidado de novo; o usuário é reativado pelo fluxo próprio, ainda não especificado ([FEAT-USER-012](feat-user-012-convite-de-funcionario.md)).

> **PENDENTE:** definir a reativação do usuário: quem reativa, se a lista restritiva impede e como o novo vínculo é informado.

> **PENDENTE:** conciliar a situação "Bloqueado" do Mapa do Módulo com a inativação, conforme a seção 23.3 das Regras de negócio de Estrutura Organizacional.
