# Regras do aplicativo: Vínculos

**Spec**: [../spec.md](../spec.md) | **Plano**: [../plan.md](../plan.md) | **Data**: 2026-12-04

Regras de apresentação e de montagem de requisições das telas de Vínculos desta spec, com os casos de teste Jest que as provam. O contrato oficial continua em [`docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml`](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml); este arquivo não o substitui. Nenhuma regra abaixo decide o que o servidor decide: bloqueios, ciclo, situação dos itens e permissões vêm sempre do `org-api`.

Os testes ficam em `apps/mobile/src/features/links/__tests__/`, salvo indicação: as funções puras em `link-model.test.js`, `link-blocked-removal.test.js`, `created-item-handoff.test.js` e `selection-actions.test.js`; as telas, no modo de mock, em um arquivo por história (`link-property-type-sectors.test.js`, `link-sector-job-titles.test.js`, `link-job-title-parent.test.js` e `link-created-item.test.js`), com os ajustes de `link-screens.test.js`.

## 1. Barra de ação fixa (D2 e D3)

| Regra | Caso de teste |
| --- | --- |
| `countSelectionChanges` é o tamanho da diferença simétrica | `[a,b]`→`[a,c]` = 2; `[a]`→`[a]` = 0; marcar e desmarcar o mesmo item = 0; ordem diferente = 0 |
| Sem mudanças: rótulo **Salvar alterações** e botão desabilitado | Abrir a seleção sem tocar em nada |
| Com N mudanças: **Salvar alterações (N)** habilitado; **Cancelar** disponível | Marcar um setor e desmarcar outro: "(2)" |
| A barra fica fora da área de rolagem | Teste de layout: a barra é irmã do `ScrollView` |
| Durante a gravação: "Enviando…" e sem segundo envio | Dois toques seguidos no salvar |
| Sem permissão de edição: barra ausente, caixas desabilitadas | Usuário só com leitura |

## 2. Propriedades — setores do tipo (história 1)

| Regra | Caso de teste |
| --- | --- |
| Salvar abre **Esta troca vale para todo o tipo**, com **Salvar troca** e **Voltar**; nada é enviado antes de **Salvar troca** | Salvar e conferir que `replacePropertyTypeSectors` não foi chamado; tocar em **Salvar troca** e conferir uma chamada |
| O texto do aviso não afirma quantidade de propriedades (FR-017) | Conferir o texto sem dígitos de quantidade |
| **Voltar** fecha o aviso sem gravar e mantém a seleção | Tocar em **Voltar** |
| A requisição leva a lista completa, sem repetidos, e o `ETag` em `If-Match` | Conferir corpo e opção `etag` |
| Nenhum setor marcado: erro "Selecione ao menos um setor para o tipo." e nada é enviado | Desmarcar todos e salvar |
| **Limpar seleção** desmarca todos, contador "0 de Y selecionados", e as desmarcações entram em N | Tipo com 4 setores: "Salvar alterações (4)" |
| **Limpar seleção** desabilitado com 0 marcados e ausente na leitura só para consulta | Dois usuários |
| Sucesso: "Alterações salvas" com **Fechar**; N volta a 0 | Gravar no mock |
| Saída com mudanças: **Descartar alterações?** com **Sim, descartar** e **Continuar editando**; sem mudanças, sai sem perguntar | **Cancelar**, **Voltar** e voltar do Android |
| 412: aviso "Esta lista foi alterada" e **Recarregar e revisar**; nada gravado; **Recarregar e revisar** relê a lista e o `ETag` | Mock com versão alterada |
| 409 `SECTOR_HAS_LINKED_USERS`: pop-up "Não é possível remover" com as propriedades e os usuários ativos, **Ver colaboradores** e **Entendi**; lista sem mudança; texto sem convites como impedimento | Mock com usuários ativos |
| **Ver colaboradores** do bloqueio de setor abre a lista de usuários filtrada pelo primeiro setor de `details.sectors` (DOC-066 b6 e b8) | Tocar e conferir a rota com `sectorId` |
| Complemento dos convites só com `details.effects.pendingInvitationsCount` > 0, no singular e no plural, sem "e quem enviou cada um será avisado" (pendência 4) | Mocks com 0, 1 e 3 convites |
| Retirada só com convites pendentes (sem usuários ativos) é gravada | Mock sem usuários e com convites |
| 503 `SERVICE_UNAVAILABLE`: aviso de erro de gravação, seleção mantida, mesmo botão tenta de novo | Mock com o Serviço de Usuários indisponível |
| 400 e 403: mensagens da seção 4.5 das Mensagens de Estrutura Organizacional | Mocks das duas recusas |

## 3. Setores — lista e cargos do setor (história 2)

| Regra | Caso de teste |
| --- | --- |
| **Adicionar setor** na barra fixa, só com `structures.sectors.create`, fora do vazio e do sem permissão | Usuário com e sem a permissão; lista vazia |
| Sem resultados: **Limpar busca** limpa busca e filtros | Busca sem correspondência |
| Seleção: contador, N no botão, "Alterações salvas", **Sim, descartar** | Como na seção 2 |
| "+ Adicionar cargo" só com todas as `JOB_TITLE_FORM_PERMISSIONS` (D13) | Usuário com as três permissões e usuário só com `structures.jobTitles.create` |
| Lista vazia é enviada | Desmarcar todos e salvar: `jobTitleIds: []` |
| 409 `JOB_TITLE_HAS_LINKED_USERS`: "Não é possível retirar o cargo" (um) ou "…os cargos" (vários) com "{cargo}: {n} ocupantes", **Ver colaboradores** e **Entendi**; sem convites como impedimento | Mocks com um e com dois cargos |
| **Ver colaboradores** do bloqueio de cargo abre a lista de usuários filtrada pelo primeiro cargo de `details.jobTitles` (DOC-066 b7 e b8) | Tocar e conferir a rota com `jobTitleId` |
| Retirada de cargo só com convites pendentes é gravada | Mock sem ocupantes e com convites |
| 409 `SECTOR_ALREADY_INACTIVE`: aviso de setor inativo; nada muda | Mock com setor inativo |
| 412: "Esta lista foi alterada" e **Recarregar e revisar** | Mock com versão alterada |

## 4. Cargos — lista e cargo superior (história 3)

| Regra | Caso de teste |
| --- | --- |
| Card: nome, "Cargo superior: {cargo}" ou "Sem cargo superior", situação e "N perfis" | Cargos com e sem superior |
| **Adicionar cargo** na barra fixa, só com todas as `JOB_TITLE_FORM_PERMISSIONS` (D13) | Usuário com as três permissões; só com `structures.jobTitles.create`; sem nenhuma |
| **Adicionar cargo** do estado "Nenhum cargo disponível" só com todas as `JOB_TITLE_FORM_PERMISSIONS` | Catálogo com um único cargo e usuário só com `structures.jobTitles.create` |
| Título "Cargo superior — {cargo}", subtítulo e bloco "Árvore de cargos" | Abrir a tela |
| O seletor não oferece o próprio cargo nem os de baixo; oferece "Sem cargo superior" | Já coberto pelos testes da TASK-ORG-067; manter |
| Mudar a escolha: **Salvar alterações (1)**; voltar à escolha gravada: desabilitado | Escolher e desfazer |
| Salvar chama só `updateJobTitleParent` com `{ parentJobTitleId }`; "Sem cargo superior" vai como `null`; nenhuma chamada de perfis | Conferir as chamadas do mock |
| `JOB_TITLE_HIERARCHY_CYCLE`: mensagem no campo, a escolha fica, salvar desabilitado; outra escolha reabilita | Árvore alterada no mock depois da carga |
| Cargo escolhido inativado depois da carga: mensagem de cargo inativo no campo, salvar desabilitado | Mock com o cargo inativado |
| Nenhum outro cargo: "Nenhum cargo disponível" com **Adicionar cargo** | Catálogo com um único cargo |
| O bloco de perfis continua com gravação própria; sair com mudança em qualquer bloco pede o descarte | Mudar só o perfil e sair |

## 5. Cadastro aberto por Vínculos (história 4, D6)

| Regra | Caso de teste |
| --- | --- |
| "+ Adicionar setor" e "+ Adicionar cargo" ficam no fim da lista do bloco e abrem `/sectors/new?origin=links` e `/job-titles/new?origin=links` | Tocar e conferir a rota |
| Os botões das listas de Vínculos abrem o cadastro sem `origin` | Tocar em **Adicionar setor** da lista |
| Com `origin=links`, concluir o cadastro volta sem a confirmação de três ações e oferece o item | Teste da tela de cadastro com o parâmetro |
| De volta à seleção, o item novo aparece marcado, as marcas anteriores continuam e N inclui o item; nada é gravado | Marcar um setor, cadastrar outro e voltar: "(2)" e nenhuma chamada de substituição |
| Cancelar o cadastro volta sem marcar nada | Abrir e cancelar |
| `takeCreatedItem` devolve o item uma vez; sem espera do mesmo tipo, `offerCreatedItem` é ignorado | Testes unitários do módulo |
| Cargo criado com falha nos perfis: o pop-up "Perfis não gravados" aparece e, ao fechar, volta à seleção com o cargo marcado | Mock com falha em `replaceJobTitleRoles` |

## 6. Verificação manual

Os detalhes visuais (posição da barra fixa sobre a área segura, botão de contorno no fim da lista, **Limpar seleção** junto ao contador, erro no campo do VINC 13.1) são conferidos contra os frames listados no `spec.md`, com o resultado na descrição do PR, conforme o [guia de validação](../quickstart.md).
