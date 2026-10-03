---
tipo: feature
status: aprovado
identificador: FEAT-ARQ-005
modulo: arquivos
area: produto
atualizado_em: 2026-10-03
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-03
tags:
  - tipo/feature
  - status/aprovado
  - modulo/arquivos
  - area/produto
---

# FEAT-ARQ-005 — Permissões de visualização de pastas e arquivos

## Objetivo

Permitir definir quem pode ver cada pasta e cada arquivo, de modo que um colaborador só encontre e abra os arquivos que lhe são permitidos.

## Atores

- Colaborador autenticado com permissão de definir o acesso a pastas e arquivos.
- Colaborador que consulta os arquivos.
- Serviço de Arquivos, que guarda as permissões e decide o acesso, conforme o [ADR-003](../../../02-arquitetura/adrs/ADR-003-armazenamento-de-arquivos-no-amazon-s3.md).

## Pré-condições

- A pasta ou o arquivo existe.

## Fluxo principal

1. O colaborador autorizado abre as permissões de uma pasta ou de um arquivo.
2. O colaborador define quem pode visualizar.
3. O sistema registra a alteração no histórico.
4. A partir daí, listagens, buscas e pré-visualização respeitam a permissão definida.

## Fluxos alternativos e exceções

| Situação | Resultado esperado |
| --- | --- |
| Colaborador sem permissão tenta abrir o arquivo | O acesso é negado, e o colaborador é informado da falta de permissão, conforme o [ADR-019](../../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md) |
| Colaborador sem permissão de definir acesso | As permissões não podem ser alteradas por ele |

## Regras relacionadas

| Regra | Aplicação nesta feature |
| --- | --- |
| ADR-003 | O Serviço de Arquivos guarda as permissões e autoriza o acesso |
| Decisão de Eduardo Kipper, 2026-10-03 | Permissões são concedidas apenas pelo perfil, que define a permissão e o escopo; cargo não concede permissão |
| ADR-019 | Resposta de acesso negado |
| ADR-008 | Alteração de permissão é registrada na auditoria |

## Estados e validações

| Elemento | Comportamento |
| --- | --- |
| Sem permissão | Estado "Sem permissão" do Mapa do Módulo (status: em revisão) |
| Listagem e busca | Não mostram arquivos que o colaborador não pode visualizar |

## Critérios de aceite

- [ ] Um colaborador sem permissão de visualização não vê o arquivo nas listagens nem na busca.
- [ ] Um colaborador sem permissão de visualização não consegue abrir o arquivo e vê a indicação de falta de permissão.
- [ ] Depois que a permissão é concedida, o colaborador passa a ver e abrir o arquivo.
- [ ] A alteração de permissão fica registrada no histórico, com responsável e data.

## Referências

- [ADR-003 — Armazenamento de arquivos no Amazon S3](../../../02-arquitetura/adrs/ADR-003-armazenamento-de-arquivos-no-amazon-s3.md)
- [ADR-019 — Respostas e erros de autorização](../../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md)
- [ADR-008 — Retenção e integridade da auditoria](../../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md)
- [Mapa do Módulo — Gestão de Cadastros, Acessos e Arquivos](../../../05-experiencia-do-usuario/sitemap/mapa-do-modulo-gestao-de-cadastros-acessos-e-arquivos.md), seções 6.3, 9.4, 16 e 17 (status: em revisão)

## Pendências

> **PENDENTE:** definir como restringir a visualização de uma pasta ou de um arquivo específico usando apenas perfil, permissão e escopo. O escopo do [ADR-007](../../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md) tem cinco valores fixos, `self`, `team`, `sector`, `property` e `managementChain`, e não prevê restrição por pasta ou por arquivo; acrescentar um valor exige alteração de contrato e novo ADR.

> **PENDENTE:** definir se a permissão de uma pasta vale para os arquivos dentro dela, e se um arquivo pode ter permissão diferente da pasta.

> **PENDENTE:** definir se o arquivo herda a permissão do registro a que está vinculado, como o usuário ou a propriedade.

> **PENDENTE:** definir quem pode alterar permissões de pastas e arquivos.
