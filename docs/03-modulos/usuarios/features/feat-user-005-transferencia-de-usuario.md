---
tipo: feature
status: aprovado
identificador: FEAT-USER-005
modulo: usuarios
area: produto
atualizado_em: 2026-10-02
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-03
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

- Recursos Humanos e Administrador.
- Serviço de Usuários, que executa a transferência, conforme o [ADR-016](../../../02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md).

## Pré-condições

- O usuário está ativo e tem vínculo oficial.
- A transferência pode ser iniciada pela tela da propriedade, mas é executada pelo Serviço de Usuários.

## Fluxo principal

1. O colaborador escolhe o usuário e o destino: propriedade, setor e cargo.
2. O sistema valida a compatibilidade do destino.
3. O colaborador confirma a transferência.
4. O vínculo anterior é encerrado com histórico, e o novo vínculo passa a valer.
5. O gestor do usuário passa a ser derivado da estrutura do destino.

## Fluxos alternativos e exceções

| Situação | Resultado esperado |
| --- | --- |
| Destino incompleto ou incompatível | A transferência não é feita, e o colaborador é informado |
| Destino rejeitado | Ver pendência |
| Transferência cancelada antes de efetivada | Ver pendência |

## Regras relacionadas

As regras abaixo estão nas [Regras de negócio de Estrutura Organizacional](../../estrutura-organizacional/regras-de-negocio.md) (status: em revisão; numeração provisória).

| Regra | Aplicação nesta feature |
| --- | --- |
| `RB-GCA-100` a `RB-GCA-100-D` | Transferência entre propriedades, com setor e cargo obrigatórios no destino e histórico |
| `RB-GCA-101` a `RB-GCA-101-V` | Transferência entre setores, com envio pela origem e aceite pelo destino |
| `RB-GCA-103` a `RB-GCA-103-AF` | Aceite, cancelamento, efetivação imediata ou agendada e impedimentos |
| `RB-GCA-102` a `RB-GCA-102-E` | Troca de cargo no mesmo setor, com data, motivo e autor |
| `RB-GCA-105-E` | Gestor derivado do destino |

## Estados e validações

| Elemento | Comportamento |
| --- | --- |
| Vínculo | O usuário tem sempre um único vínculo oficial ativo |
| Histórico | O vínculo anterior é encerrado, e não apagado |
| Confirmação | A transferência é ação sensível e exige confirmação, conforme a seção 16 do Mapa do Módulo (status: em revisão) |

## Critérios de aceite

- [ ] Depois da transferência, o usuário tem um único vínculo oficial ativo, no destino.
- [ ] O vínculo anterior aparece encerrado no histórico, com data e autor.
- [ ] Uma transferência para destino incompatível não é feita.
- [ ] O gestor exibido passa a ser o do destino.
- [ ] A transferência só acontece depois da confirmação.

## Referências

- [ADR-016 — Mutações de colaboradores no Serviço de Usuários](../../../02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md), operação de transferência
- [ADR-008 — Retenção e integridade da auditoria](../../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md)
- [Casos de uso de Estrutura Organizacional](../../estrutura-organizacional/casos-de-uso.md), "Transferir Usuário de Propriedade" e "Transferir Usuário de Setor" (status: em revisão)

## Pendências

> **PENDENTE:** decidir se a transferência tem aceite pelo destino, rejeição com motivo, cancelamento, reenvio e agendamento, como preveem as regras, ou se é imediata, como descrevem os Fluxos principais do usuário de Estrutura Organizacional. A operação única do ADR-016 não cobre esse fluxo.

> **PENDENTE:** definir quem representa a origem e o destino quando há aceite.

> **PENDENTE:** o contrato do Serviço de Usuários não existe. Ele é tratado na [TASK-DOC-030](../../../09-tasks/documentacao/task-doc-030-elaborar-contrato-openapi-de-usuarios.md).
