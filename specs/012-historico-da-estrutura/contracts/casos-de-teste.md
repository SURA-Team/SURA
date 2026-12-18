# Casos de teste: Histórico de propriedades, setores e cargos

Cada cenário de aceite da [spec](../spec.md) tem ao menos um teste automatizado (constituição, princípio VI). O contrato oficial é o [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml); esta pasta não o substitui.

Camadas: **U** unitário, **C** contrato, **I** integração com PostgreSQL, **A** aplicativo (Jest), **M** verificação manual, com o resultado no PR.

## História 1 — Gravar o histórico

| Cenário | O que o teste confere | Camadas |
| --- | --- | --- |
| 1.1 | Edição da propriedade gera `updated` só com os campos mudados, valor anterior, novo, autor e instante da alteração; edição sem mudança não gera item | U, I |
| 1.2 | Troca do nome do setor e do cargo gera `updated` com `name`; no cargo, o valor anterior é o da linha travada, com duas edições simultâneas | U, I |
| 1.3 | Inativação e reativação de propriedade, setor e cargo geram o item, com `changes` vazia; cadastro gera `created` | U, I |
| 1.4 | `managersChanged` na edição, na reativação e na inativação da propriedade, na troca do setor na propriedade, na transferência, na inativação do usuário e na retirada do setor do tipo, com a `origin` certa; repetir `applyUserPropertyManagerChange` com a mesma chave não duplica | U, I |
| 1.5 | 400, 403, 409, 412 e 428 não geram item, em cada operação de escrita | C |
| 1.6 | Falha ao gravar o item desfaz a alteração; falha da alteração não deixa item | I |
| 1.7 | `UPDATE`, `DELETE` e `TRUNCATE` recusados pelo banco com o papel da aplicação, e os privilégios revogados; o repositório não tem método de alterar nem de excluir | U, I |
| 1.8 | Os eventos de auditoria de cada operação são os mesmos de antes | U |
| 1.9 | `linksChanged` nos três vínculos, no histórico de cada registro afetado; lista igual não gera item | U, I |
| 1.9 | Efeitos da SPEC-010: setor inativado e cargo superior inativado ou excluído | U, I |
| Borda | Serviço de Usuários fora ou lento: a alteração conclui com o nome nulo, depois de uma tentativa com limite de 1 segundo; o circuito do histórico aberto não afeta a troca de responsáveis | U, C |
| Borda | Só os campos da lista fechada entram em `changes` | U |

## História 2 — Consultar, filtrar e exportar

| Cenário | O que o teste confere | Camadas |
| --- | --- | --- |
| 2.1 | Ordem, paginação e formato de `HistoryEntry` nas quatro consultas, conferidos com o contrato; a tela mostra data, autor, ação, campos e motivo | C, I, A |
| 2.2 | Filtros de período e ação, sozinhos e juntos; "Cargo superior" envia `linksChanged`; estado sem resultados | C, I, A |
| 2.3 | Período invertido dá 400 com `details.field` `occurredTo`; a tela mostra o HIST 12.17 e não consulta | C, A |
| 2.4 | 403 sem a permissão nas cinco operações; a tela mostra o HIST 12.20 | C, A |
| 2.5 | Consultar e exportar não criam item | C |
| 2.6 | O histórico do setor na propriedade junta os itens do setor e os daquele par, sem os de outra propriedade | C, I |
| 2.6 | CSV com as colunas, os filtros e os nomes gravados, uma linha por campo, fórmula neutralizada e hora de Brasília; teto com 400; auditoria com a quantidade de linhas | U, C, I |
| 2.6 | A tela exporta com os filtros ativos e trata exportando, concluída e erro; sem "Entradas e saídas"; "Ver histórico" só com a permissão | A |
| 2.7 | Com escopo: 200 na própria propriedade e no setor nela; 403 em outra, em setor e em cargo, inclusive com identificador inexistente; 503 com o vínculo indisponível | C |
| FR-010 | Carregando, vazio, erro, indisponível, sem conexão e erro ao carregar mais | A |
| SC-005 | Primeira página de um registro com 1.000 itens em até 2 segundos | I |

## História 3 — "Histórico recente"

| Cenário | O que o teste confere | Camadas |
| --- | --- | --- |
| 3.1 | `getProperty` traz 5 itens; setor e cargo pedem `pageSize=5`; o bloco leva ao histórico completo | C, A |
| 3.2 | Sem a permissão, o campo não existe, o bloco não aparece e nada é consultado; com a permissão só com escopo, setor e cargo também não mostram | C, A |
| 3.3 | Registro sem itens mostra o vazio; só com o cadastro, mostra o item | A |
| Borda | Vínculo indisponível omite `history`, sem derrubar o detalhe, e a tela mostra o HIST 12.06 | C, A |

## História 4 — "Ver alterações"

| Cenário | O que o teste confere | Camadas |
| --- | --- | --- |
| 4.1 | Campos alterados com o valor de quando abriu e o atual; erro ao carregar a versão atual, com nova tentativa | A |
| 4.2 | Sem autor nem data, sem exigir a permissão e sem chamar o histórico; várias edições no meio mostram a diferença até a atual | A |
| 4.3 | Descartar pede confirmação; revisar destaca os campos e envia o `ETag` atual | A |

## Verificações manuais

| Item | O que conferir |
| --- | --- |
| HIST 12.01 a 12.26 e PROP 09.30 a 09.41 | Cada tela com o frame, pelo MCP do Figma; resultado por tela no PR |
| Arquivo exportado | Abrir numa planilha, no Android e no iOS |
