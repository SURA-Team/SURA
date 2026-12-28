# Modelo de dados: Vínculos — setores do tipo, cargos do setor e cargo superior

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-04, revisto em 2026-12-07 (DEC-045: §3 e §5; §6 novo) em 2026-12-09 (esclarecimento de 2026-12-09 do `spec.md`: §2, §3 e §5 revistos; §6 sai) e em 2026-12-13 (frames VINC 08.xx e DEC-064, D16: §2, §3 e §4)

Esta spec não cria tabela, coluna, migração nem campo de contrato (D1 da [pesquisa](research.md)). As entidades persistidas são as do `org-api`, descritas no [Contrato OpenAPI de Estrutura Organizacional](../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml), e não são repetidas aqui. Este arquivo descreve o que o aplicativo lê delas e o estado das telas.

## 1. Dados lidos do contrato

| Entidade da spec | Operação | O que a tela usa |
| --- | --- | --- |
| Tipo de propriedade | `getPropertyTypeSectors` | `type`, `sectors[]` (`id`, `name`) e o cabeçalho `ETag` |
| Setor | `listSectors` (sem `status`: só ativos) | `id`, `name`, `presence`, `status`, quantidade de cargos |
| Lista vinculada — setores do tipo | `getPropertyTypeSectors` e `replacePropertyTypeSectors` | Lista completa de `sectorIds` e o `ETag` enviado em `If-Match` |
| Lista vinculada — cargos do setor | `getSectorJobTitles` e `replaceSectorJobTitles` | Lista completa de `jobTitleIds` e o `ETag` enviado em `If-Match` |
| Cargo | `listJobTitles` (sem `status`: só ativos; `descendantOf` para os cargos abaixo), `getJobTitle` | `id`, `name`, `status`, `parentJobTitleId` |
| Cargo superior | `updateJobTitleParent` | Corpo `{ parentJobTitleId }`, com o id escolhido ou `null` |

## 2. Recusas tratadas

| Operação | Resposta | Código | Tratamento na tela |
| --- | --- | --- | --- |
| `replacePropertyTypeSectors` | 409 | `SECTOR_HAS_LINKED_USERS` | Pop-up "Não é possível retirar o setor" com uma linha por propriedade de `details.sectors[].properties[]` ("N pessoas"), a nota fixa dos convites e **Entendi** (VINC 08.20; D8 e D16) |
| `replaceSectorJobTitles` | 409 | `JOB_TITLE_HAS_LINKED_USERS` | Pop-up "Não é possível retirar o cargo" com uma linha por cargo de `details.jobTitles[]` ("N pessoas ativas"), a nota fixa dos convites e **Entendi** (VINC 08.41; D8 e D16) |
| `replaceSectorJobTitles` | 409 | `SECTOR_ALREADY_INACTIVE` | Pop-up "Este setor está inativo" com **Entendi** (VINC 08.42); nada muda |
| As duas substituições | 412 / 428 | `PRECONDITION_FAILED` / `PRECONDITION_REQUIRED` | Aviso "Esta lista foi alterada" e **Atualizar e revisar** (VINC 08.19 e 08.40; D3 e D16) |
| As duas substituições | 400 | `VALIDATION_ERROR` | Mensagem de item inexistente ou inativo; nada muda |
| As duas substituições | 403 | `FORBIDDEN` | Pop-up sem o nome técnico da permissão (ADR-019) ou, em setor não permitido, a mensagem da seção 4.5 |
| As duas substituições | 503 | `SERVICE_UNAVAILABLE` | Aviso "Serviço indisponível" com **Tentar novamente**, que repete a gravação; seleção mantida (VINC 08.21; D10 e D16) |
| `updateJobTitleParent` | 400 / 409 | `VALIDATION_ERROR` em `parentJobTitleId` / `JOB_TITLE_HIERARCHY_CYCLE` | Mensagem no campo; a escolha fica; salvar desabilitado até outra escolha (D7) |
| Todas | 0 | `NETWORK_ERROR` | Leitura: erro de carregamento com **Tentar novamente**; gravação: aviso "Sem internet. …" com **Tentar novamente**, seleção ou escolha mantida (VINC 08.22, 08.43 e 08.61; D10 e D16) |

## 3. Estado das telas de seleção

Estado local de cada tela, sem persistência.

| Campo | Tipo | Regra |
| --- | --- | --- |
| `choices` | lista de `{ id, name }` | Todos os itens ativos (`listAllActiveSectors` ou `listAllActiveJobTitles`) mais os vinculados, por nome (`buildChoices`, já existente) (D14 revista em 2026-12-09). Item já vinculado que ficou inativo aparece marcado, para poder ser desmarcado. O item recém-cadastrado (`takeItemHandoff`, D6) entra marcado em `selectedIds` depois da releitura dos ativos |
| `saved` | `{ ids, etag }` | O que veio da última leitura ou gravação com sucesso |
| `selectedIds` | lista de ids | Seleção em andamento |
| `changesCount` | número | `countSelectionChanges(saved.ids, selectedIds)`: tamanho da diferença simétrica (D2) |
| `isDirty` | booleano | `changesCount > 0` e a pessoa pode editar |
| `isConflict` | booleano | Verdadeiro depois de 412 ou 428 até **Atualizar e revisar** |
| `createdIds` | lista de ids | Itens recém-cadastrados nesta tela (D6), para o selo "Novo"; zera depois de gravar ou de **Atualizar e revisar** |
| selos | por item | `selectionBadges(saved.ids, selectedIds, createdIds)`: "Adicionado", "Retirado" e "Novo" (FR-021, D16) |
| `toast` | texto ou nulo | "Alterações salvas." ou "… cadastrado e marcado. Salve para aplicar." no aviso escuro (D16) |

Transições:

```text
carregando ──leitura ok──> preenchido (ou vazio, sem nenhum item ativo: VINC 08.15 e 08.36)
carregando ──falha──> erro de carregamento | sem permissão (403)
preenchido ──marca/desmarca/Limpar seleção──> preenchido com N mudanças
preenchido ──+ Adicionar──> cadastro ──concluir──> preenchido com o item novo marcado e "… cadastrado e marcado. Salve para aplicar." (sem gravar)
preenchido com N > 0 ──Salvar alterações (N)──> [setores do tipo: aviso de alcance] ──> enviando
preenchido sem nenhum cargo marcado (cargos do setor) ──Salvar──> confirmação do VINC 08.31 ──Salvar mesmo assim──> enviando
enviando ──200──> aviso "Alterações salvas."; saved = resposta; N = 0; sem selos
enviando ──409 bloqueio──> pop-up de bloqueio; seleção mantida
enviando ──412/428──> conflito; botão vira "Atualizar e revisar"
enviando ──503 ou rede──> aviso com "Tentar novamente"; seleção mantida
conflito ──Atualizar e revisar──> saved e selectedIds = lista atual; aviso das mudanças
preenchido com N > 0 ──Cancelar/Voltar──> "Descartar alterações?" ──Sim, descartar──> sai
```

## 4. Estado da tela do cargo superior

| Campo | Tipo | Regra |
| --- | --- | --- |
| `savedParent` | id ou `""` | `""` representa "Sem cargo superior" e vai como `null` |
| `selectedParent` | id ou `""` | Escolha em andamento |
| `parentOptions` | lista | "Sem cargo superior" e os cargos ativos fora de `{próprio cargo} ∪ descendentes` (DEC-014), mais o cargo superior atual |
| `rejectedParentIds` | conjunto de ids | Cargos recusados pelo servidor nesta tela (ciclo, próprio cargo, inativo) (D7) |
| `parentFieldError` | texto ou nulo | Mensagem da recusa, associada ao campo |
| `changesCount` | 0 ou 1 | 1 quando `selectedParent !== savedParent` |
| Salvar habilitado | booleano | `changesCount === 1` e `selectedParent ∉ rejectedParentIds` e não está enviando |

Árvore de cargos (VINC 08.50, D16): a partir dos cargos ativos já lidos para o seletor, a cadeia de `parentJobTitleId` acima do cargo (até o topo), o próprio cargo ("Este cargo") e os cargos cujo `parentJobTitleId` é o cargo; a árvore mostra a escolha em andamento, e não a gravada, como nos VINC 08.52 e 08.53.

O bloco de perfis mantém o estado que já tem hoje (`savedRoles` e `selectedRoles`), com gravação própria (D7).

## 5. Passagem de itens entre telas (D6, revista pela DEC-045 e em 2026-12-09)

**Desde 2026-12-09**, só existem `createdSector` e `createdJobTitle`, do cadastro (`origin=links`) direto para a seleção que o abriu (setores do tipo ou cargos do setor); `sectorsToAdd` e `jobTitlesToAdd` saem com a lista completa. A tabela abaixo é a da DEC-045, mantida como registro.

Valores em memória do módulo `features/links/item-handoff.js`, de vida curta, com uma espera por tipo de passagem (`HANDOFF_KINDS`):

| Tipo | De → para | Contexto (`startItemHandoff`) | Valor (`offerItemHandoff`) |
| --- | --- | --- | --- |
| `sectorsToAdd` | lista completa de setores → setores do tipo | `{ lockedIds }`: ids de `choices` | lista de `{ id, name }` escolhidos |
| `jobTitlesToAdd` | lista completa de cargos → cargos do setor | `{ lockedIds, name }`: ids de `choices` e nome do setor | lista de `{ id, name }` escolhidos |
| `createdSector` | cadastro de setor (`origin=links`) → lista completa de setores | nenhum | `{ id, name }` |
| `createdJobTitle` | cadastro de cargo (`origin=links`) → lista completa de cargos | nenhum | `{ id, name }` |

Cada espera guarda `awaiting` (verdadeiro depois de `startItemHandoff`), `context` e `value`. `offerItemHandoff` é ignorado sem espera daquele tipo; `takeItemHandoff(kind)` devolve o valor uma vez e limpa a espera. Nada é gravado no aparelho.

## 6. Estado da lista completa (D15)

> **Sai em 2026-12-09** (esclarecimento de 2026-12-09 do `spec.md`, que substitui a DEC-045): não há lista completa. A seção fica como registro do que a Fase 6B do `tasks.md` remove.

| Campo | Tipo | Regra |
| --- | --- | --- |
| `lockedIds` | conjunto de ids | Do contexto da passagem: itens que já estão na seleção, marcados, desabilitados e com "· já vinculado" |
| `search` | texto | Busca por nome, com atraso (`useDebouncedValue`); mudar a busca recomeça da página 1 |
| `items`, `totalItems`, `hasMore` | da leitura | `useLoadMoreList` com `listSectors` ou `listJobTitles`, 8 por página, sem `status` (só ativos) |
| `picked` | mapa `id` → `{ id, name }` | Itens escolhidos, mantidos entre buscas e páginas; o item recém-cadastrado entra nele |
| `pickedCount` | número | Tamanho de `picked`: "N novos selecionados" e "Adicionar N setores/cargos"; com 0, "Adicionar" desabilitado |

Transições:

```text
sem contexto ──ao abrir──> volta à seleção (router.replace)
carregando ──leitura ok──> preenchido | sem resultados (com busca) | vazio (sem busca)
carregando ──falha──> erro de carregamento (Tentar novamente)
preenchido ──marca/desmarca──> pickedCount muda
qualquer estado ──+ Cadastrar novo──> cadastro ──concluir──> relê e marca o item novo
pickedCount > 0 ──Adicionar N──> volta à seleção com os itens (sem gravar)
pickedCount > 0 ──Cancelar/Voltar──> "Descartar alterações?" ──Sim, descartar──> volta sem itens
```
