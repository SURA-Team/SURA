---
tipo: feature
status: aprovado
identificador: FEAT-ORG-006
modulo: estrutura-organizacional
area: produto
atualizado_em: 2026-12-14
tags:
  - tipo/feature
  - status/aprovado
  - modulo/estrutura-organizacional
  - area/produto
---

# FEAT-ORG-006 — Histórico de propriedades, setores e cargos

## Objetivo

Permitir consultar as alterações feitas em uma propriedade, em um setor ou em um cargo: o que mudou, quem mudou, quando e por quê.

O histórico é um registro próprio do Serviço de Estrutura Organizacional, separado da trilha de auditoria, conforme o [ADR-029 — Histórico funcional separado da trilha de auditoria](../../../02-arquitetura/adrs/ADR-029-historico-funcional-separado-da-auditoria.md). Ele mostra ao colaborador a evolução do registro e não serve de prova: em disputa, vale a trilha de auditoria do [ADR-008 — Retenção e integridade da auditoria](../../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md).

## Atores

- Colaborador com a permissão `structures.history.read`, com escopo `property`. No MVP, só o Administrador recebe essa permissão, por decisão de Eduardo Kipper de 2026-11-06, registrada na decisão DOC-064 do Suricato, na [TASK-DOC-064 — Definir o histórico e o "Ver alterações" da Estrutura Organizacional](../../../09-tasks/documentacao/task-doc-064-historico-e-ver-alteracoes.md). As permissões de cada ação ficam na [Matriz de permissões de Estrutura Organizacional](../matriz-de-permissoes.md).

## Pré-condições

- O registro existe.
- O colaborador tem a permissão `structures.history.read`.

## Fluxo principal

1. O colaborador abre o detalhe da propriedade, do setor ou do cargo. O detalhe mostra o "Histórico recente", com as 5 alterações mais recentes do registro.
2. O colaborador acessa o histórico completo do registro.
3. O sistema exibe as alterações da mais recente para a mais antiga, cada uma com data e hora, quem fez, ação, campos alterados com o valor anterior e o novo e motivo, quando houver.
4. O colaborador pode filtrar o histórico por período e por tipo de ação.

Eventos, campos exibidos, quantidade de itens no detalhe e filtros: decisão de Eduardo Kipper de 2026-11-06, registrada na decisão DOC-064 do Suricato.

## Ações registradas

| Ação | Quando entra no histórico |
| --- | --- |
| Cadastro | O registro é criado |
| Edição | Algum dado cadastral do registro muda, inclusive o nome (`RN-ORG-69` e `RN-ORG-90`) |
| Inativação | O registro é inativado |
| Reativação | O registro é reativado |
| Troca de responsáveis | Um responsável é incluído, substituído ou encerrado (`RN-ORG-23`) |
| Vínculos | Um vínculo do registro é criado ou encerrado, como o vínculo Setor × Propriedade (`RN-ORG-20`) |

Os vínculos que entram na ação "Vínculos" são três, por decisão de Eduardo Kipper de 2026-12-02, registrada na [SPEC-012 — Histórico de propriedades, setores e cargos](../../../../specs/012-historico-da-estrutura/spec.md) (FR-013):

- o setor na propriedade, criado ou encerrado pela mudança dos setores do tipo de propriedade, no histórico da propriedade e no do setor;
- o cargo na lista de cargos do setor, no histórico do setor e no do cargo;
- o cargo superior na árvore de cargos, no histórico do cargo.

Os vínculos de colaboradores ficam fora: pertencem ao Serviço de Usuários (ADR-016) e têm histórico próprio.

## Fluxos alternativos e exceções

| Situação | Resultado esperado |
| --- | --- |
| Colaborador sem permissão, no detalhe do registro | O "Histórico recente" não aparece, e nenhum aviso é exibido no lugar dele |
| Colaborador sem permissão, no histórico completo | O histórico não é exibido, e o colaborador é informado da falta de permissão |
| Tentativa de alteração bloqueada | Não aparece no histórico funcional; fica em registro técnico separado |
| Nenhuma alteração no período ou no tipo filtrado | A lista aparece vazia, com o estado vazio da especificação de UX/UI |

## Regras relacionadas

As regras abaixo estão nas [Regras de negócio de Estrutura Organizacional](../regras-de-negocio.md) (status: em revisão).

| Regra | Aplicação nesta feature |
| --- | --- |
| `RN-ORG-147` a `RN-ORG-160` | Conteúdo, imutabilidade e retenção do histórico; consulta não gera histórico; tentativas bloqueadas ficam fora |
| `RN-ORG-162` | O histórico fica em área separada da situação atual |
| `RN-ORG-69`, `RN-ORG-90`, `RN-ORG-20` e `RN-ORG-23` | Trocas de nome e encerramentos de vínculo e de responsabilidade entram no histórico |

## Estados e validações

| Elemento | Comportamento |
| --- | --- |
| Item do histórico | Data e hora, quem fez, ação, campos com o valor anterior e o novo, e motivo, quando houver |
| Histórico recente | As 5 alterações mais recentes, no detalhe do registro |
| Filtros | Período e tipo de ação |
| Imutabilidade | Itens do histórico não podem ser alterados nem apagados (ADR-029) |
| Retenção | Por tempo indeterminado (`RN-ORG-157`), conforme o ADR-029 |

## Critérios de aceite

- [ ] O histórico de uma propriedade mostra o cadastro e cada edição, com responsável, data e hora.
- [ ] Uma edição aparece no histórico com o valor anterior e o novo.
- [ ] O histórico de um setor e o de um cargo mostram a troca de nome.
- [ ] A inativação, a reativação e a troca de responsáveis aparecem no histórico do registro.
- [ ] O detalhe da propriedade, do setor e do cargo mostra as 5 alterações mais recentes.
- [ ] O filtro por período e o filtro por tipo de ação mostram só as alterações que atendem a eles.
- [ ] Consultar o histórico não cria novo item no histórico.
- [ ] Um colaborador sem `structures.history.read` não consegue consultar o histórico.
- [ ] Para um colaborador sem `structures.history.read`, o detalhe do registro não mostra o "Histórico recente" nem aviso de falta de permissão no lugar dele.

## Referências

- [ADR-029 — Histórico funcional separado da trilha de auditoria](../../../02-arquitetura/adrs/ADR-029-historico-funcional-separado-da-auditoria.md)
- [ADR-035 — Histórico da estrutura no detalhe e permissão própria de consulta](../../../02-arquitetura/adrs/ADR-035-historico-da-estrutura-no-detalhe-e-permissao-propria.md)
- [ADR-008 — Retenção e integridade da auditoria](../../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md)
- [Contrato OpenAPI de Estrutura Organizacional](../../../04-contratos/openapi/estrutura-organizacional.openapi.yaml), operações `listPropertyHistory`, `listSectorHistory` e `listJobTitleHistory` e campo `history` da propriedade, propostos na TASK-DOC-064
- [Especificação de UX/UI — Estrutura Organizacional](../../../05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md), "Histórico recente" e "Ver alterações"
- [Casos de uso de Estrutura Organizacional](../casos-de-uso.md), "Consultar Histórico da Propriedade", "Consultar Histórico do Setor", "Consultar Histórico do Cargo" e "Auditar Alterações de Vínculo" (status: em revisão)
- [Fluxos principais do usuário de Estrutura Organizacional](../../../05-experiencia-do-usuario/userflows/fluxos-principais-do-usuario-estrutura-organizacional.md), seção 8
- [TASK-ORG-058 — Implementar o histórico de propriedades, setores e cargos](../../../09-tasks/backend/task-org-058-operacoes-de-historico.md)

## Escopo da permissão

Com o escopo `property`, `structures.history.read` dá acesso só ao histórico da própria propriedade e ao do setor nela. O histórico do setor e o do cargo, que não são de uma propriedade só, exigem a permissão sem escopo. A decisão, de Eduardo Kipper em 2026-11-24, está na [SPEC-020 — Escopo das permissões no backend e no aplicativo](../../../../specs/020-escopo-de-permissoes/spec.md) (FR-009), e a [SPEC-012 — Histórico de propriedades, setores e cargos](../../../../specs/012-historico-da-estrutura/spec.md) (FR-008) a aplica.
