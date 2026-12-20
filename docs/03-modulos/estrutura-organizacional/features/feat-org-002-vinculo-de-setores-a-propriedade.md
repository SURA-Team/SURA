---
tipo: feature
status: aprovado
identificador: FEAT-ORG-002
modulo: estrutura-organizacional
area: produto
atualizado_em: 2026-11-17
tags:
  - tipo/feature
  - status/aprovado
  - modulo/estrutura-organizacional
  - area/produto
---

# FEAT-ORG-002 — Vínculo de setores ao tipo de propriedade

## Objetivo

Permitir definir quais setores existem em cada tipo de propriedade — Hotel ou Sede —, de modo que todas as propriedades do tipo assumam os mesmos setores, com os cargos já vinculados a eles, e consultar o detalhe de um setor dentro de uma propriedade.

## Atores

- Recursos Humanos e Administrador, que vinculam setores aos tipos de propriedade e definem responsáveis.
- Demais perfis, que consultam conforme a [Matriz de permissões de Estrutura Organizacional](../matriz-de-permissoes.md) (status: em revisão).

## Pré-condições

- Os setores a vincular estão ativos.

## Fluxo principal

1. O colaborador abre Vínculos → Propriedades, escolhe o tipo de propriedade, Sede ou Hotéis, e vê os setores dele, conforme a [FEAT-ORG-008 — Vínculos](feat-org-008-vinculos.md). A alteração dos setores do tipo é feita só nessa tela, e não no cadastro da propriedade nem no do setor.
2. O colaborador marca e desmarca setores e confirma, depois do aviso de que a lista vale para todas as propriedades do tipo.
3. O sistema substitui de uma vez a lista de setores do tipo, conforme o [ADR-017](../../../02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md).
4. Todas as propriedades do tipo passam a ter exatamente esses setores, com os cargos vinculados a cada um. Uma propriedade cadastrada depois já começa com os setores do seu tipo.
5. A presença de cada setor, em hotéis ou na sede, é recalculada a partir dos vínculos.
6. O colaborador abre uma propriedade, vê os setores que ela tem pelo seu tipo, abre um deles e vê a situação do vínculo, os responsáveis específicos, os usuários ativos e os cargos do setor.

## Fluxos alternativos e exceções

| Situação | Resultado esperado |
| --- | --- |
| Algum setor da lista não existe | Nada é alterado, e o colaborador é informado |
| Algum setor da lista não é permitido ao colaborador | Nada é alterado, e o colaborador é informado da falta de permissão |
| Lista com o mesmo setor repetido | O setor é considerado uma vez, sem erro |
| Setores do tipo alterados por outra pessoa durante a edição | A edição não é salva; o colaborador recarrega e vê o que mudou |
| Retirada de setor que tem usuários ativos ou convites pendentes em qualquer propriedade do tipo | Nada é alterado, e o colaborador vê quais propriedades impediram a retirada |
| Tentativa de mudar os setores de uma única propriedade | Não é possível; os setores da propriedade vêm do tipo |
| Tentativa de mudar o tipo de uma propriedade já cadastrada | Não é possível; o tipo é definido no cadastro |

## Regras relacionadas

As regras abaixo estão nas [Regras de negócio de Estrutura Organizacional](../regras-de-negocio.md) (status: em revisão).

| Regra | Aplicação nesta feature |
| --- | --- |
| Seção 4.2 | O setor é global, e a disponibilidade na propriedade vem do vínculo |
| `RN-ORG-41` a `RN-ORG-49` | Responsáveis opcionais do setor na propriedade; na falta, vale o responsável da propriedade |
| `RN-ORG-55` a `RN-ORG-58` | Encerramento do vínculo preserva o histórico e é bloqueado por usuários ativos ou convites pendentes |
| `RN-ORG-77` | Cargo só fica disponível na propriedade se o setor estiver vinculado |
| `RN-ORG-164` e `RN-ORG-171` | Conteúdo do detalhe do setor na propriedade; vínculos encerrados ficam fora das consultas principais |

## Estados e validações

| Elemento | Comportamento |
| --- | --- |
| Setores do tipo | Editáveis como uma lista única por tipo de propriedade |
| Setores da propriedade | Somente leitura; são os setores do tipo da propriedade |
| Presença do setor | Calculada pelo sistema a partir dos vínculos; não é informada pelo colaborador. Pode estar vazia |
| Alteração da lista | Tudo ou nada: ou a lista inteira é aplicada, ou nada muda |
| Bloqueio da retirada | Uma única propriedade do tipo com usuários ativos ou convites pendentes no setor impede a retirada |

## Critérios de aceite

- [ ] Depois de confirmar a lista de um tipo, todas as propriedades desse tipo passam a ter exatamente os setores marcados.
- [ ] Uma propriedade cadastrada depois da confirmação já tem os setores do seu tipo.
- [ ] Os cargos vinculados a um setor aparecem em todas as propriedades do tipo que tem o setor.
- [ ] Uma lista com um setor inexistente não altera nenhum vínculo.
- [ ] Uma lista com um setor não permitido ao colaborador não altera nenhum vínculo.
- [ ] Setores repetidos na lista não geram erro nem vínculo duplicado.
- [ ] A retirada de um setor com usuários ativos ou convites pendentes em alguma propriedade do tipo não altera nenhum vínculo e informa as propriedades que impediram a retirada.
- [ ] A presença do setor muda conforme os tipos de propriedade aos quais ele está vinculado.
- [ ] Uma edição feita sobre uma versão desatualizada dos setores do tipo é recusada.
- [ ] Não há opção de alterar os setores de uma única propriedade nem o tipo de uma propriedade já cadastrada.
- [ ] Os setores do tipo só são alterados em Vínculos → Propriedades; os cadastros de propriedade e de setor não oferecem essa alteração.
- [ ] O detalhe do setor na propriedade mostra responsáveis específicos, usuários ativos e cargos.

## Referências

- [FEAT-ORG-008 — Vínculos](feat-org-008-vinculos.md)
- [Contrato OpenAPI de Estrutura Organizacional](../../../04-contratos/openapi/estrutura-organizacional.openapi.yaml), a ser atualizado pela [TASK-DOC-038](../../../09-tasks/documentacao/task-doc-038-completar-contrato-de-estrutura-para-as-features.md)
- [Casos de uso de Estrutura Organizacional](../casos-de-uso.md), "Vincular Setor à Propriedade" e "Definir Responsável pelo Setor" (status: em revisão)
- [ADR-017 — Presença multivalorada e vínculo atômico de setores](../../../02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md)
- [ADR-019 — Respostas e erros de autorização](../../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md), código `SECTOR_HAS_LINKED_USERS`
- [TASK-ORG-002 — Controle otimista e vínculo atômico de setores](../../../09-tasks/backend/task-org-002-controle-otimista-e-vinculo-de-setores.md)
- [TASK-ORG-006 — Ajustar o aplicativo às decisões de Estrutura Organizacional](../../../09-tasks/frontend/task-org-006-ajustes-do-aplicativo-de-estrutura.md)

## Pendências

Ações do setor dentro da propriedade, pela decisão [DOC-068](https://suricatotask.lovable.app/decisoes) do Suricato, do Tech Lead, com respostas de 2026-11-03 a 2026-11-15, registrada na [TASK-DOC-068](../../../09-tasks/documentacao/task-doc-068-decidir-as-acoes-do-setor-na-propriedade.md): detalhe do setor na propriedade (q1 a q5), troca de responsáveis (q6 a q10) e histórico com exportação em CSV (q17 e q18) entram no MVP. "Inativar setor nesta propriedade" não existe, porque a inativação do setor vale para todas as propriedades (q11 e q13, ADR-017), e a exportação de dados do setor também não (q15).

O contrato descreve as operações aprovadas, ainda não implementadas: `getPropertySector` (detalhe, com a situação "Com colaboradores"), `getPropertySectorManagers` e `replacePropertySectorManagers` (consulta e substituição dos responsáveis específicos, de 0 a 5, só colaboradores do setor naquela propriedade, com a permissão `structures.propertySectorManagers.update`, ADR-036), `listPropertySectorHistory` e `exportPropertySectorHistory` (histórico e CSV), além do filtro opcional `sectorId` em `listPropertyLinkedUsers` para a lista de colaboradores do setor. A implementação é da [TASK-ORG-063](../../../09-tasks/backend/task-org-063-setor-na-propriedade.md) e da [TASK-ORG-066](../../../09-tasks/frontend/task-org-066-integrar-o-setor-na-propriedade-com-a-api.md).

Decisões do executor da TASK-DOC-068, pelo ADR-032, descritas em `replacePropertySectorManagers`: a transferência para fora do setor ou da propriedade encerra a responsabilidade, como a inativação (`RN-ORG-111` e nova versão da `RN-ORG-51`), e a permissão aceita o escopo `property`.
