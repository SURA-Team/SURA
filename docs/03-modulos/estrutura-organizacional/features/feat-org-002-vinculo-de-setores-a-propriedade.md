---
tipo: feature
status: aprovado
identificador: FEAT-ORG-002
modulo: estrutura-organizacional
area: produto
atualizado_em: 2026-10-02
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-03
tags:
  - tipo/feature
  - status/aprovado
  - modulo/estrutura-organizacional
  - area/produto
---

# FEAT-ORG-002 — Vínculo de setores à propriedade

## Objetivo

Permitir definir quais setores existem em cada propriedade e consultar o detalhe de um setor dentro de uma propriedade.

## Atores

- Recursos Humanos e Administrador, que vinculam setores e definem responsáveis.
- Demais perfis, que consultam conforme a [Matriz de permissões de Estrutura Organizacional](../matriz-de-permissoes.md) (status: em revisão).

## Pré-condições

- A propriedade está em situação que aceita vínculos, e os setores estão ativos.

## Fluxo principal

1. O colaborador abre a propriedade e escolhe editar os setores vinculados.
2. O colaborador marca e desmarca setores e confirma.
3. O sistema substitui de uma vez a lista de setores da propriedade, conforme o [ADR-017](../../../02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md).
4. A presença de cada setor, em hotéis ou na sede, é recalculada a partir dos vínculos.
5. O colaborador abre um setor vinculado e vê a situação do vínculo, os responsáveis específicos, os usuários ativos e os cargos do setor.

## Fluxos alternativos e exceções

| Situação | Resultado esperado |
| --- | --- |
| Algum setor da lista não existe | Nada é alterado, e o colaborador é informado |
| Algum setor da lista não é permitido ao colaborador | Nada é alterado, e o colaborador é informado da falta de permissão |
| Lista com o mesmo setor repetido | O setor é considerado uma vez, sem erro |
| Propriedade alterada por outra pessoa durante a edição | A edição não é salva; o colaborador recarrega e vê o que mudou |
| Remoção de setor com usuários ativos ou pré-cadastros na propriedade | Ver pendência |

## Regras relacionadas

As regras abaixo estão nas [Regras de negócio de Estrutura Organizacional](../regras-de-negocio.md) (status: em revisão; numeração provisória).

| Regra | Aplicação nesta feature |
| --- | --- |
| Seção 4.2 | O setor é global, e a disponibilidade na propriedade vem do vínculo |
| `RB-GCA-087` a `RB-GCA-087-H` | Responsáveis opcionais do setor na propriedade; na falta, vale o responsável da propriedade |
| `RB-GCA-089` a `RB-GCA-089-E` | Encerramento do vínculo preserva o histórico e é bloqueado por usuários ativos ou pré-cadastros |
| `RB-GCA-092-C` | Cargo só fica disponível na propriedade se o setor estiver vinculado |
| `RB-GCA-113-C` e `RB-GCA-113-J` | Conteúdo do detalhe do setor na propriedade; vínculos encerrados ficam fora das consultas principais |

## Estados e validações

| Elemento | Comportamento |
| --- | --- |
| Presença do setor | Calculada pelo sistema a partir dos vínculos; não é informada pelo colaborador. Pode estar vazia |
| Alteração da lista | Tudo ou nada: ou a lista inteira é aplicada, ou nada muda |

## Critérios de aceite

- [ ] Depois de confirmar a lista, a propriedade passa a ter exatamente os setores marcados.
- [ ] Uma lista com um setor inexistente não altera nenhum vínculo.
- [ ] Uma lista com um setor não permitido ao colaborador não altera nenhum vínculo.
- [ ] Setores repetidos na lista não geram erro nem vínculo duplicado.
- [ ] A presença do setor muda conforme os vínculos com hotéis e com a sede.
- [ ] Uma edição feita sobre uma versão desatualizada da propriedade é recusada.
- [ ] O detalhe do setor na propriedade mostra responsáveis específicos, usuários ativos e cargos.

## Referências

- [Contrato OpenAPI de Estrutura Organizacional](../../../04-contratos/openapi/estrutura-organizacional.openapi.yaml), operação `replacePropertySectors`
- [Casos de uso de Estrutura Organizacional](../casos-de-uso.md), "Vincular Setor à Propriedade" e "Definir Responsável pelo Setor" (status: em revisão)
- [ADR-017 — Presença multivalorada e vínculo atômico de setores](../../../02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md)
- [TASK-ORG-002 — Controle otimista e vínculo atômico de setores](../../../09-tasks/backend/task-org-002-controle-otimista-e-vinculo-de-setores.md)
- [TASK-ORG-006 — Ajustar o aplicativo às decisões de Estrutura Organizacional](../../../09-tasks/frontend/task-org-006-ajustes-do-aplicativo-de-estrutura.md)

## Pendências

> **PENDENTE:** definir como a substituição da lista bloqueia a remoção de um setor que ainda tem usuários ativos ou pré-cadastros na propriedade, como exigem `RB-GCA-089-A` e `RB-GCA-089-C`. O contrato não prevê esse bloqueio.

> **PENDENTE:** o contrato não tem operação para o detalhe do setor na propriedade nem para os responsáveis específicos do setor.
