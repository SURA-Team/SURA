---
tipo: feature
status: aprovado
identificador: FEAT-USER-005
modulo: usuarios
area: produto
atualizado_em: 2026-12-15
tags:
  - tipo/feature
  - status/aprovado
  - modulo/usuarios
  - area/produto
---

# FEAT-USER-005 — Transferência de usuário

## Objetivo

Permitir transferir um usuário para outra propriedade ou para outro setor, preservando o histórico do vínculo anterior.

## Atores

- Colaborador com a permissão correspondente, conforme o perfil configurado (ADR-007). Não existem perfis padrão além do `admin`, e o RH é um perfil como os demais, por decisão do Tech Lead de 2026-10-06.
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
| `RN-USER-21` a `RN-USER-25` | Transferência entre propriedades, com setor e cargo obrigatórios no destino e histórico |
| `RN-USER-26` a `RN-USER-48` | Transferência entre setores; o envio pela origem e o aceite pelo destino são recorte posterior (`RN-USER-109`) |
| `RN-USER-49` a `RN-USER-81` | Aceite, cancelamento, efetivação agendada e impedimentos: recorte posterior; vale a transferência imediata (`RN-USER-109`) |
| `RN-USER-15` a `RN-USER-20` | Troca de cargo no mesmo setor, com data, motivo e autor |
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
- [Contrato OpenAPI de Usuários](../../../04-contratos/openapi/usuarios.openapi.yaml), operações `getUserTransferOptions` (destinos no alcance de quem transfere e vínculo atual) e `transferUser` ([SPEC-019 — Opções de filtro do servidor](../../../../specs/019-opcoes-de-filtro-do-servidor/spec.md))
- [ADR-008 — Retenção e integridade da auditoria](../../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md)
- [Casos de uso de Estrutura Organizacional](../../estrutura-organizacional/casos-de-uso.md), "Transferir Usuário de Propriedade" e "Transferir Usuário de Setor" (status: em revisão)

## Pendências

A transferência é imediata, sem aceite e sem agendamento, conforme a `RN-USER-109`, que vem da pergunta q3 da decisão [DOC-069](https://suricatotask.lovable.app/decisoes), do Tech Lead, confirmada em 2026-11-06 na aba Decisões do Suricato e registrada na [TASK-DOC-069](../../../09-tasks/documentacao/task-doc-069-decidir-a-transferencia-em-lote-e-o-vinculo-do-colaborador.md). O usuário em situação de convite não é transferido, conforme a `RN-USER-108`, que vem da pergunta q2 da mesma decisão.

Decisões do executor da [TASK-DOC-069](../../../09-tasks/documentacao/task-doc-069-decidir-a-transferencia-em-lote-e-o-vinculo-do-colaborador.md), de 2026-11-13, pelo ADR-032:

- **Aceite, rejeição com motivo, cancelamento, reenvio e agendamento.** Ficam como recorte posterior e não são descontinuados, para não reutilizar identificadores nem quebrar referências. Motivo: a transferência já é imediata (`RN-USER-109`) e o contrato aprovado não tem data de efetivação. Como desfazer: reativar as regras e acrescentar a data de efetivação ao `TransferInput`, o que muda contrato, código e telas.
- **Transferência em lote**, prevista na pergunta q1 da DOC-069. Usa N chamadas de `transferUser`, sem operação nova no contrato. Cada transferência é independente, sem atomicidade entre elas, e a falha parcial é devolvida item a item. Motivo: o contrato não muda e nenhuma Task exige operação própria. Como desfazer: acrescentar uma operação em lote ao contrato, o que é acrescentar rota, sem mudar a atual.

A UX/UI respondeu às três recomendações do executor na [DEC-075](https://suricatotask.lovable.app/decisoes), e a tela está na [SPEC-018 — Transferência de colaboradores](../../../../specs/018-transferencia-de-colaboradores/spec.md):

- **Convites pendentes** (q2): ficam num bloco separado dos colaboradores, fora da seleção e da contagem, com o aviso de que serão cancelados ao inativar a propriedade;
- **Destino** (q3): quem transfere escolhe só a propriedade, e cada colaborador mantém setor e cargo. Quem não tem o setor ou o cargo no destino é recusado, e os demais seguem;
- **Resultado** (q1): a tela lista quem foi transferido e quem não foi, com o motivo de cada um e a opção de tentar de novo só nesses.
