---
tipo: feature
status: rascunho
identificador: FEAT-USER-005
modulo: usuarios
area: produto
atualizado_em: 2026-10-31
aprovado_por:
aprovado_em:
tags:
  - tipo/feature
  - status/rascunho
  - modulo/usuarios
  - area/produto
---

# FEAT-USER-005 — Transferência de usuário

## Objetivo

Permitir transferir um usuário para outra propriedade ou para outro setor, preservando o histórico do vínculo anterior.

## Atores

- Colaborador com a permissão correspondente, conforme o perfil configurado (ADR-007). Não existem perfis padrão além do `admin`, e o RH é um perfil como os demais, por decisão de Eduardo Kipper de 2026-10-06.
- Serviço de Usuários, que executa a transferência, conforme o [ADR-016](../../../02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md).

## Pré-condições

- O usuário está ativo e tem vínculo oficial.
- A transferência pode ser iniciada pela tela da propriedade, mas é executada pelo Serviço de Usuários.

## Fluxo principal

1. O colaborador escolhe o usuário e o destino: propriedade, setor e cargo.
2. O sistema valida a compatibilidade do destino.
3. O colaborador confirma a transferência.
4. O vínculo anterior é encerrado com histórico, e o novo vínculo passa a valer na própria operação, sem aceite do destino e sem agendamento (`RN-USER-109`).
5. O gestor do usuário passa a ser derivado da estrutura do destino.

## Fluxos alternativos e exceções

| Situação | Resultado esperado |
| --- | --- |
| Destino incompleto ou incompatível | A transferência não é feita, e o colaborador é informado |
| Usuário em situação de convite (convidado, convite expirado ou convite cancelado) | A transferência não é feita. Para outro vínculo, o convite pendente é cancelado e um novo convite é enviado, conforme a [FEAT-USER-012](feat-user-012-convite-de-funcionario.md) (`RN-USER-108`) |
| Destino rejeitado | Não ocorre: a transferência é imediata (`RN-USER-109`). O fluxo de aceite tem recorte posterior; ver pendência |
| Transferência cancelada antes de efetivada | Não ocorre: a transferência é imediata (`RN-USER-109`). O fluxo de aceite tem recorte posterior; ver pendência |

## Regras relacionadas

As regras abaixo estão nas [Regras de negócio de Estrutura Organizacional](../../estrutura-organizacional/regras-de-negocio.md) (status: em revisão).

| Regra | Aplicação nesta feature |
| --- | --- |
| ` | Transferência entre propriedades, com setor e cargo obrigatórios no destino e histórico |
| ` | Transferência entre setores, com envio pela origem e aceite pelo destino |
| ` | Aceite, cancelamento, efetivação imediata ou agendada e impedimentos |
| ` | Troca de cargo no mesmo setor, com data, motivo e autor |
| `RN-ORG-118` | Gestor derivado do destino |
| `RN-USER-11` | Um único vínculo oficial ativo, com os anteriores encerrados no histórico |
| `RN-USER-108` | Usuário em situação de convite não é transferido |
| `RN-USER-109` | Transferência imediata, sem aceite e sem agendamento |

## Estados e validações

| Elemento | Comportamento |
| --- | --- |
| Vínculo | O usuário tem sempre um único vínculo oficial ativo (`RN-USER-11`) |
| Histórico | O vínculo anterior é encerrado, e não apagado |
| Confirmação | A transferência é ação sensível e exige confirmação, conforme a seção 16 do Mapa do Módulo (status: em revisão) |

## Critérios de aceite

- [ ] Depois da transferência, o usuário tem um único vínculo oficial ativo, no destino.
- [ ] O vínculo anterior aparece encerrado no histórico, com data e autor.
- [ ] Uma transferência para destino incompatível não é feita.
- [ ] O gestor exibido passa a ser o do destino.
- [ ] A transferência só acontece depois da confirmação.
- [ ] Um usuário em situação de convite não é transferido, e nada muda no convite.

## Referências

- [ADR-016 — Mutações de colaboradores no Serviço de Usuários](../../../02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md), operação de transferência
- [ADR-008 — Retenção e integridade da auditoria](../../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md)
- [Casos de uso de Estrutura Organizacional](../../estrutura-organizacional/casos-de-uso.md), "Transferir Usuário de Propriedade" e "Transferir Usuário de Setor" (status: em revisão)

## Pendências

A transferência é imediata, sem aceite e sem agendamento, conforme a `RN-USER-109`, registrada pelo agente de IA em 2026-10-31, por instrução de Guilherme Fischer, na [TASK-DOC-069](../../../09-tasks/documentacao/task-doc-069-decidir-a-transferencia-em-lote-e-o-vinculo-do-colaborador.md). O usuário em situação de convite não é transferido, conforme a `RN-USER-108`, registrada da mesma forma.

> **PENDENTE:** decidir se as regras de aceite pelo destino, rejeição com motivo, cancelamento, reenvio e agendamento são descontinuadas ou mantidas como recorte posterior. Responsável: Eduardo Kipper. Pergunta 2 da [página de decisões da TASK-DOC-069](https://claude.ai/artifact/DqZqekX75ibB6q3h16T8Wh).

> **PENDENTE:** definir quem representa a origem e o destino quando há aceite, se o aceite for mantido como recorte posterior.

> **PENDENTE:** decidir se a transferência de vários colaboradores para um mesmo destino usa N chamadas de `transferUser` ou uma operação própria no contrato de Usuários, com a atomicidade, o comportamento de falha parcial e, se houver operação, o limite por lote. Responsável: Eduardo Kipper. Pergunta 1 da [página de decisões da TASK-DOC-069](https://claude.ai/artifact/DqZqekX75ibB6q3h16T8Wh).

> **PENDENTE:** definir como a tela de colaboradores vinculados da propriedade trata os convites pendentes, que não são transferidos. Responsável: Bianca Volpato. Pergunta 3 da [página de decisões da TASK-DOC-069](https://claude.ai/artifact/DqZqekX75ibB6q3h16T8Wh).

> **PENDENTE:** definir se, na transferência pela tela da propriedade, quem transfere escolhe só a propriedade de destino, mantendo setor e cargo de cada colaborador, ou também setor e cargo. Responsável: Bianca Volpato. Pergunta 4 da [página de decisões da TASK-DOC-069](https://claude.ai/artifact/DqZqekX75ibB6q3h16T8Wh).

> **PENDENTE:** definir como a conclusão da transferência de vários colaboradores mostra os que não puderam ser transferidos. Responsável: Bianca Volpato. Pergunta 5 da [página de decisões da TASK-DOC-069](https://claude.ai/artifact/DqZqekX75ibB6q3h16T8Wh).

> **PENDENTE:** o contrato do Serviço de Usuários não existe. Ele é tratado na [TASK-DOC-030](../../../09-tasks/documentacao/task-doc-030-elaborar-contrato-openapi-de-usuarios.md).
