# Regras do aplicativo: Vínculos

**Spec**: [../spec.md](../spec.md) | **Plano**: [../plan.md](../plan.md) | **Data**: 2026-12-04, revistas em 2026-12-07 (DEC-045: seções 2, 3 e 5; seção 5A nova) em 2026-12-09 (esclarecimento de 2026-12-09 do `spec.md`: seções 2, 3 e 5 revistas; seção 5A sai) e em 2026-12-13 (frames VINC 08.xx e DEC-064, D16: seções 1 a 4)

Regras de apresentação e de montagem de requisições das telas de Vínculos desta spec, com os casos de teste Jest que as provam. O contrato oficial continua em [`docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml`](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml); este arquivo não o substitui. Nenhuma regra abaixo decide o que o servidor decide: bloqueios, ciclo, situação dos itens e permissões vêm sempre do `org-api`.

Os testes ficam em `apps/mobile/src/features/links/__tests__/`, salvo indicação: as funções puras em `link-model.test.js`, `link-blocked-removal.test.js`, `item-handoff.test.js` e `selection-actions.test.js`; as telas, no modo de mock, em um arquivo por história (`link-property-type-sectors.test.js`, `link-sector-job-titles.test.js`, `link-job-title-parent.test.js` e `link-created-item.test.js`) e, até a Fase 6B do `tasks.md`, a lista completa em `link-add-list.test.js`, que sai com ela; com os ajustes de `link-screens.test.js`.

## 1. Barra de ação fixa (D2 e D3)

| Regra | Caso de teste |
| --- | --- |
| `countSelectionChanges` é o tamanho da diferença simétrica | `[a,b]`→`[a,c]` = 2; `[a]`→`[a]` = 0; marcar e desmarcar o mesmo item = 0; ordem diferente = 0 |
| Sem mudanças: rótulo **Salvar alterações** e botão desabilitado | Abrir a seleção sem tocar em nada |
| Com N mudanças: **Salvar alterações (N)** habilitado; **Cancelar** disponível | Marcar um setor e desmarcar outro: "(2)" |
| A barra fica fora da área de rolagem | Teste de layout: a barra é irmã do `ScrollView` |
| Durante a gravação: "Salvando…" e sem segundo envio (VINC 08.09) | Dois toques seguidos no salvar |
| Selo por item: "Adicionado", "Retirado" e, no recém-cadastrado, "Novo" (FR-021) | `selectionBadges([a,b], [a,c], [c])`: b Retirado; c Adicionado e Novo; desfazer tira o selo |
| Sucesso: aviso "Alterações salvas." na tela, sem pop-up; N volta a 0 e os selos somem (VINC 08.10 e 08.32) | Gravar no mock |
| Carregando, erro, vazio e sem permissão mostram a barra com o salvar desabilitado (VINC 08.14 a 08.16 e 08.35 a 08.37) | Mock com falha e vazio |
| Sem permissão de edição: barra ausente, caixas desabilitadas | Usuário só com leitura |

## 2. Propriedades — setores do tipo (história 1)

| Regra | Caso de teste |
| --- | --- |
| A seleção mostra todos os setores ativos, com os do tipo marcados; setor do tipo que ficou inativo aparece marcado (D14 revista) | Tipo com 3 setores e 6 ativos: 6 linhas, "3 de 6 selecionados" |
| Sem nenhum setor ativo: "Nenhum setor ativo cadastrado" com **Adicionar setor** para quem pode cadastrar (VINC 08.15) | Mock sem setores ativos |
| "+ Adicionar setor" aparece só com `structures.sectors.create` e abre `/sectors/new?origin=links`, depois de `startItemHandoff("createdSector")` (D5 e D6 revistas) | Usuário com e sem a permissão; tocar e conferir a rota |
| Na volta do cadastro, o setor novo entra marcado, as marcas anteriores continuam, N o inclui e aparece "Setor cadastrado e marcado. Salve para aplicar."; nada é gravado (VINC 08.13) | Marcar um setor, cadastrar outro e voltar: "Salvar alterações (2)" e nenhuma chamada a `replacePropertyTypeSectors` |
| Salvar abre "A mudança vale para todas as propriedades deste tipo", com **Salvar alterações** e **Voltar**; nada é enviado antes do **Salvar alterações** do aviso (VINC 08.08) | Salvar e conferir que `replacePropertyTypeSectors` não foi chamado; confirmar e conferir uma chamada |
| Cada linha mostra o nome e os tipos de propriedade do setor ("Hotéis", "Hotéis e Sede") (VINC 08.06) | Setor com presença nos dois tipos |
| O texto do aviso não afirma quantidade de propriedades (FR-017) | Conferir o texto sem dígitos de quantidade |
| **Voltar** fecha o aviso sem gravar e mantém a seleção | Tocar em **Voltar** |
| A requisição leva a lista completa, sem repetidos, e o `ETag` em `If-Match` | Conferir corpo e opção `etag` |
| Nenhum setor marcado: erro "Marque pelo menos um setor para salvar." e nada é enviado (VINC 08.11) | Desmarcar todos e salvar |
| **Limpar seleção** desmarca todos, contador "0 de Y selecionados", e as desmarcações entram em N | Tipo com 4 setores: "Salvar alterações (4)" |
| **Limpar seleção** desabilitado com 0 marcados e ausente na leitura só para consulta | Dois usuários |
| Saída com mudanças: **Descartar alterações?** com **Sim, descartar** e **Continuar editando**; sem mudanças, sai sem perguntar | **Cancelar**, **Voltar** e voltar do Android |
| 412: aviso "Esta lista foi alterada" ("Outra pessoa mudou os setores enquanto você editava. …") e **Atualizar e revisar**; nada gravado; **Atualizar e revisar** relê a lista e o `ETag` (VINC 08.19) | Mock com versão alterada |
| 409 `SECTOR_HAS_LINKED_USERS`: pop-up "Não é possível retirar o setor", "{setor} tem pessoas ativas nestas propriedades. Transfira as pessoas antes de retirar o setor. Nada foi alterado.", uma linha por propriedade com "N pessoas", a nota "Convites pendentes não impedem: eles serão cancelados ao retirar." e só **Entendi** (VINC 08.20, D8 e D16); lista sem mudança | Mock com usuários ativos; conferir que não há **Ver colaboradores** |
| Retirada só com convites pendentes (sem usuários ativos) é gravada | Mock sem usuários e com convites |
| 503 `SERVICE_UNAVAILABLE`: aviso "Serviço indisponível" com **Tentar novamente**, que repete a gravação; seleção mantida (VINC 08.21) | Mock com o Serviço de Usuários indisponível |
| Falha de rede na gravação: "Sem internet. Suas marcações continuam aqui e podem ser salvas quando a internet voltar." com **Tentar novamente** (VINC 08.22) | Mock com `NETWORK_ERROR` |
| Só consulta: "Você pode ver, mas não editar, os setores deste tipo." acima do bloco (VINC 08.12) | Usuário só com leitura |
| 400 e 403: mensagens da seção 4.5 das Mensagens de Estrutura Organizacional | Mocks das duas recusas |

## 3. Setores — lista e cargos do setor (história 2)

| Regra | Caso de teste |
| --- | --- |
| **Adicionar setor** na barra fixa, só com `structures.sectors.create`, fora do vazio e do sem permissão | Usuário com e sem a permissão; lista vazia |
| Sem resultados: **Limpar busca** limpa busca e filtros | Busca sem correspondência |
| Seleção: contador, N no botão, "Alterações salvas", **Sim, descartar** | Como na seção 2 |
| A seleção mostra todos os cargos ativos do catálogo, com os do setor marcados (D14 revista); sem nenhum, "Nenhum cargo ativo no catálogo" com **Adicionar cargo** (VINC 08.36) | Setor com 2 cargos e catálogo com 6 ativos: "2 de 6 selecionados" |
| "+ Adicionar cargo" aparece só com `canCreateJobTitle` e abre `/job-titles/new?origin=links`; volta com o cargo marcado, "Cargo cadastrado e marcado. Salve para aplicar." e "Salvar alterações (1)", sem gravar (D5, D6 e D13 revistas, VINC 08.34) | Usuário com e sem as permissões; cadastrar e voltar |
| Nenhum cargo marcado: confirmação "O setor vai ficar sem cargos" com **Salvar mesmo assim** e **Voltar**; só **Salvar mesmo assim** envia `jobTitleIds: []` (VINC 08.31, FR-022) | Desmarcar todos e salvar; confirmar e voltar |
| 409 `JOB_TITLE_HAS_LINKED_USERS`: "Não é possível retirar o cargo", "Estes cargos têm pessoas ativas no setor {setor}. …", uma linha por cargo com "N pessoas ativas", a nota dos convites e só **Entendi** (VINC 08.41, D8 e D16) | Mocks com um e com dois cargos; conferir que não há **Ver colaboradores** |
| Retirada de cargo só com convites pendentes é gravada | Mock sem ocupantes e com convites |
| 409 `SECTOR_ALREADY_INACTIVE`: pop-up "Este setor está inativo" com **Entendi**; nada muda (VINC 08.42) | Mock com setor inativo |
| 412: "Esta lista foi alterada" e **Atualizar e revisar** (VINC 08.40) | Mock com versão alterada |
| Linhas só com o nome do cargo e sem **Limpar seleção** (VINC 08.29) | Abrir a seleção |

## 4. Cargos — lista e cargo superior (história 3)

| Regra | Caso de teste |
| --- | --- |
| Card: nome, "Cargo superior: {cargo}" ou "Sem cargo superior", situação e "N perfis" | Cargos com e sem superior |
| **Adicionar cargo** na barra fixa, só com todas as `JOB_TITLE_FORM_PERMISSIONS` (D13) | Usuário com as três permissões; só com `structures.jobTitles.create`; sem nenhuma |
| **Adicionar cargo** do estado "Nenhum cargo disponível" só com todas as `JOB_TITLE_FORM_PERMISSIONS` | Catálogo com um único cargo e usuário só com `structures.jobTitles.create` |
| Título "Cargo superior — {cargo}", subtítulo e bloco "Árvore de cargos" com os cargos acima, "Este cargo" e os de baixo; campo em bloco próprio com a ajuda e a nota "Ao salvar, muda só o cargo superior. …" (VINC 08.50) | Abrir a tela |
| Folha "Escolha quem fica acima" com **Confirmar**, que só muda a escolha na tela (VINC 08.51) | Escolher e confirmar |
| O seletor não oferece o próprio cargo nem os de baixo; oferece "Sem cargo superior" | Já coberto pelos testes da TASK-ORG-067; manter |
| Mudar a escolha: **Salvar alterações (1)**; voltar à escolha gravada: desabilitado | Escolher e desfazer |
| Salvar chama só `updateJobTitleParent` com `{ parentJobTitleId }`; "Sem cargo superior" vai como `null`; nenhuma chamada de perfis | Conferir as chamadas do mock |
| `JOB_TITLE_HIERARCHY_CYCLE`: "Escolha outro cargo. Este já está abaixo do cargo que você está editando." no campo, a escolha fica, salvar desabilitado; outra escolha reabilita (VINC 08.55) | Árvore alterada no mock depois da carga |
| Cargo escolhido inativado depois da carga: "Este cargo foi inativado. Escolha outro cargo." no campo, salvar desabilitado (VINC 08.56) | Mock com o cargo inativado |
| Sucesso: aviso "Alterações salvas." na tela (VINC 08.54) | Gravar no mock |
| Nenhum outro cargo: "Nenhum cargo disponível" com **Adicionar cargo** | Catálogo com um único cargo |
| O bloco de perfis continua com gravação própria; sair com mudança em qualquer bloco pede o descarte | Mudar só o perfil e sair |

## 5. Cadastro aberto por Vínculos (história 4, D6 revista pela DEC-045 e em 2026-12-09)

| Regra | Caso de teste |
| --- | --- |
| "+ Adicionar setor" e "+ Adicionar cargo" das seleções abrem `/sectors/new?origin=links` e `/job-titles/new?origin=links` | Tocar e conferir a rota |
| Os botões das listas de Vínculos e o do estado vazio do cargo superior abrem o cadastro sem `origin` | Tocar em **Adicionar setor** da lista |
| Com `origin=links`, concluir o cadastro volta sem a confirmação de três ações e oferece o item como `createdSector` ou `createdJobTitle` | Teste da tela de cadastro com o parâmetro |
| De volta à seleção, o item novo aparece marcado, com o aviso "… cadastrado e marcado. Salve para aplicar.", e as marcas anteriores continuam; nada é gravado (VINC 08.13 e 08.34) | Marcar um setor, cadastrar outro e voltar: "Salvar alterações (2)" |
| Cancelar o cadastro volta à seleção sem marcar nada | Abrir e cancelar |
| `takeItemHandoff` devolve o valor uma vez; sem espera do mesmo tipo, `offerItemHandoff` é ignorado; esperas de tipos diferentes não se sobrescrevem | Testes unitários do módulo, com `createdSector` e `createdJobTitle` |
| Cargo criado com falha nos perfis: o pop-up "Perfis não gravados" aparece e, ao fechar, volta à seleção com o cargo marcado | Mock com falha em `replaceJobTitleRoles` |

## 5A. Lista completa — adicionar setor ou cargo (DEC-045, D15)

> **Sai em 2026-12-09** (esclarecimento de 2026-12-09 do `spec.md`, que substitui a DEC-045): não há lista completa, e estas regras e o `link-add-list.test.js` saem na Fase 6B do `tasks.md`. A tabela fica como registro.

| Regra | Caso de teste |
| --- | --- |
| Título, subtítulo, bloco "Todos os setores" ou "Todos os cargos", descrição e busca dos frames VINC 15 e 16 | Abrir as duas listas |
| Lê `listSectors` ou `listJobTitles` sem `status`, 8 por página, com a busca; mudar a busca recomeça da página 1 | Conferir os parâmetros das chamadas |
| Itens que já estão na seleção aparecem marcados, desabilitados e com "· já vinculado"; tocar não muda nada | `lockedIds` com 2 ids |
| Marcar mostra "1 novo selecionado" e "Adicionar 1 setor"; dois, "2 novos selecionados" e "Adicionar 2 setores"; com 0, "Adicionar" desabilitado | Marcar e desmarcar |
| A escolha continua depois de mudar a busca ou de **Mostrar mais** | Marcar, buscar outro nome, limpar a busca |
| "Mostrando X de N setores" e **Mostrar mais N** (pendência 7) | Catálogo com 20 setores |
| Sem resultado para a busca: "Nenhum resultado" e "Nenhum setor encontrado para "{busca}". Confira a escrita ou cadastre um novo setor."; o mesmo para cargo (VINC 16.1) | Busca sem correspondência |
| "+ Cadastrar novo setor" só com `structures.sectors.create`; "+ Cadastrar novo cargo" só com todas as `JOB_TITLE_FORM_PERMISSIONS` (D13) | Usuários com e sem as permissões |
| **Adicionar N** oferece os itens escolhidos (`sectorsToAdd` ou `jobTitlesToAdd`) e volta; nenhuma gravação | Conferir `offerItemHandoff`, `router.back()` e nenhuma substituição |
| **Cancelar** e voltar com N > 0 pedem **Descartar alterações?**; com N = 0, voltam direto (pendência 7) | Os dois casos |
| Sem contexto da passagem, volta à seleção sem ler nada | Abrir a rota direto |
| Erro de carregamento (503 e falha de rede) com **Tentar novamente** | Mock com falha |

## 6. Verificação manual

Os detalhes visuais (posição da barra fixa sobre a área segura, botão de contorno no fim da lista, **Limpar seleção** junto ao contador, erro no campo do VINC 13.1, aviso "… cadastrado e marcado. Salve para aplicar." dos VINC 08.13 e 08.34) são conferidos contra os frames listados no `spec.md`, com o resultado na descrição do PR, conforme o [guia de validação](../quickstart.md).
