# Regras do aplicativo: Cargos

**Spec**: [../spec.md](../spec.md) | **Plano**: [../plan.md](../plan.md) | **Data**: 2026-12-03 | **Atualizado em**: 2026-12-10 (respostas da UX/UI e DEC-096)

Regras de apresentação e de montagem de requisições das telas de cargo, com os casos de teste Jest que as provam. O contrato oficial continua em [`docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml`](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml); este arquivo não o substitui. Nenhuma regra abaixo decide o que o servidor decide: unicidade do nome, bloqueio da inativação e contagens vêm sempre do `org-api`.

## 1. Lista: filtro, carga e sem conexão (D5, D6 e D8)

| Regra | Caso de teste |
| --- | --- |
| A lista abre com `status=all`, `sortBy=name`, `sortOrder=asc`, `page=1`, `pageSize=10` | Abrir a lista no modo API e conferir a primeira chamada |
| "Situação": Todas → `all`; Ativas → `active`; Inativas → `inactive` | Escolher cada opção e conferir a requisição |
| O painel "Filtrar cargos" tem só "Situação"; nenhum campo "Setor" | Abrir o painel e conferir os campos |
| "Ver N cargos" usa `totalItems` de `listJobTitles` com a busca e a situação escolhidas e `pageSize=1`; 0 mostra "Ver 0 cargos"; 1 mostra "Ver 1 cargo"; na falha, "Ver cargos" | Quatro respostas simuladas |
| Chip só com "Ativas" ou "Inativas"; **Limpar filtros** e "Limpar" voltam a `status=all` | Aplicar, limpar, conferir o estado e a requisição |
| "Mostrar mais N": N = mínimo entre 10 e o que falta; some na última página | Total 23: "Mostrar mais 10", depois "Mostrar mais 3", depois some |
| "Mostrando X de Y cargos" acumula, sem repetir itens; "cargo" no singular com total 1 | Total 1 e total 23; página seguinte com um item já carregado |
| Falha em "Mostrar mais" mantém os itens e mostra, abaixo do botão, "Não foi possível carregar mais itens." com **Tentar novamente**, só para a próxima página (CARG 07.11) | Segunda página com erro |
| Falha de rede com cargos já na tela → faixa "Sem internet. Sua busca continua aqui." com **Tentar novamente**; a busca e os itens ficam; **Cadastrar cargo** desabilitado enquanto a faixa aparece (CARG 07.13; D8; DEC-096 q3) | `NETWORK_ERROR` na busca depois da primeira página |
| Falha de rede sem nenhuma página carregada → erro de carregamento com **Tentar novamente** (CARG 07.10; D8) | `NETWORK_ERROR` na primeira carga |
| **Cadastrar cargo**, sem ícone, fica na barra fixa só para quem tem `JOB_TITLE_FORM_PERMISSIONS`; no estado vazio, dentro do cartão e também na barra fixa (CARG 07.01 e 07.08; DEC-096 q1; D18) | Usuário com e sem as permissões; lista vazia |
| Busca sem retorno mostra "0 cargos", "Nenhum cargo encontrado" e **Limpar busca**, que limpa busca e filtro (CARG 07.09; DEC-096 q2) | Busca sem correspondência |
| Sem `structures.jobTitles.read`, aviso "sem permissão" com **Voltar ao início**, sem busca nem filtros | Usuário sem a permissão |
| Vínculos → Cargos não oferece "Todas" e continua sem `status` por padrão | Teste da tela de Vínculos sem mudança de requisição |

## 2. Card (D7)

| Regra | Caso de teste |
| --- | --- |
| Os cargos ficam num card único, uma linha por cargo, com divisórias (CARG 07.01) | Lista com vários cargos |
| A linha mostra nome e badge com texto (D7); nenhum texto `CAR-`, nenhum setor, nenhuma quantidade de colaboradores | Cargo com `code`, com e sem descrição |
| Nome longo, com emoji ou caracteres não latinos, fica em até duas linhas, sem esconder o badge | Nome de 120 caracteres com emoji |

## 3. Cadastro (D8, D9 e D16)

| Regra | Caso de teste |
| --- | --- |
| Mostra "Etapa 1 de 2 · cerca de 1 min" e "Etapa 2 de 2 · cerca de 1 min" (CARG 07.14 e 07.17), com a barra de ação fixa | Avançar da etapa Dados para a Revisão |
| Nome vazio ou só com espaços e nenhum perfil impedem o avanço: aviso "Preencha os campos destacados para continuar." (ou "Preencha o campo destacado para continuar.", quando falta um só) acima dos campos, "Informe o nome do cargo." no nome e "Escolha pelo menos um perfil." nos perfis, cada mensagem associada ao campo (CARG 07.19; D18) | Formulário vazio; só o nome vazio |
| "Perfis do cargo" abre a folha "Perfis do cargo", de seleção múltipla, com **Confirmar (N)**; os escolhidos aparecem em chips no campo; fechar sem confirmar não muda a escolha (CARG 07.15 e 07.16; D16) | Escolher dois perfis e confirmar; escolher e fechar |
| O perfil `admin` não aparece entre as opções | `listRoles` com `admin` |
| Envio: botão "Enviando…", **Voltar** desabilitado e sem segundo envio enquanto a resposta não chega (CARG 07.20) | Dois toques seguidos |
| `JOB_TITLE_ALREADY_EXISTS` → volta à etapa de dados, com "Já existe um cargo com este nome no SURA." no campo Nome, sem o aviso acima dos campos e sem chamar `replaceJobTitleRoles` (CARG 07.21; D18) | Nome repetido no mock |
| Falha genérica em `createJobTitle` → aviso "Não foi possível salvar. Tente novamente." na revisão, com **Cadastrar cargo** disponível (CARG 07.22) | Erro 500 simulado |
| Sucesso → card "Cargo cadastrado" na própria página, no lugar do formulário e sem pop-up, com o texto da seção 3.3 das Mensagens, o resumo com os perfis e a situação, **Ver cargo**, **Voltar à lista** e **Cadastrar outro cargo**; nada cita setor nem código (CARG 07.18) | Cadastro completo |
| **Cadastrar outro cargo** reabre o formulário vazio | Tocar e conferir os campos |
| Falha em `replaceJobTitleRoles` → card "Cargo criado sem perfis" na própria página, com "\"{nome}\" foi cadastrado, mas os perfis não foram salvos. Sem perfil, o cargo não pode ser usado em convites.", **Concluir em Vínculos → Cargos** (`/links/job-titles/{id}`) e **Ver cargo** (`/job-titles/{id}`) (CARG 07.23) | Perfis com erro, inclusive `NETWORK_ERROR` |
| Falha de rede em `createJobTitle` → faixa "Sem internet. Você pode cadastrar quando a internet voltar.", sem a frase "O rascunho continua salvo" do frame (spec.md, Clarificações, sessão 2026-12-10), sem botão; o formulário mantém o preenchido e **Cadastrar cargo** fica desabilitado; a tela confere a conexão sozinha e, com ela, tira a faixa e reabilita o botão, sem reenviar (CARG 07.26; D8; DEC-096 q3) | `NETWORK_ERROR` simulado, com `isOnline` falso e depois verdadeiro |
| Falha de rede ao abrir o cadastro → erro de carregamento com "Verifique sua conexão e tente novamente." e **Tentar novamente** (seção 4.1 da especificação de UX/UI) | `NETWORK_ERROR` em `listRoles` |
| Sem as permissões do cadastro, a ação não é oferecida; `FORBIDDEN` do servidor → pop-up "Sem permissão para esta ação" com "Seu perfil não permite cadastrar cargos. Fale com o administrador do SURA." e **Entendi** (CARG 07.25) | Usuário sem permissão; resposta 403 |
| **Cancelar** sai sem pop-up e sem guardar rascunho, com ou sem campos preenchidos (DEC-099 q2; D10) | Preencher, cancelar e reabrir: formulário vazio |

## 4. Detalhe (D11, D13 e D15)

| Regra | Caso de teste |
| --- | --- |
| Topo com nome, badge e "Atualizado em DD/MM/AAAA" de `updatedAt`; "Sobre o cargo" com a descrição; nenhum `CAR-`, setor, "Propriedades" ou colaboradores (CARG 07.27) | Cargo completo |
| Sem descrição, "Sobre o cargo" mostra "Nenhuma descrição informada."; sem `updatedAt`, a data não aparece (CARG 07.28) | Cargo sem os dois |
| Com `users.roles.read`, o card "Perfis do cargo" mostra um chip por perfil, em ordem alfabética, também no cargo inativo; sem a permissão, o card não aparece e `getJobTitleRoles` não é chamada (DEC-055 q1) | Usuário com e sem `users.roles.read`; cargo ativo e inativo |
| Falha de `getJobTitleRoles` (503, outro erro ou rede) → o resto do detalhe aparece e o card mostra "Perfis indisponíveis no momento." (CARG 07.43) | Mock com o Serviço de Usuários fora do ar; `NETWORK_ERROR` só em `getJobTitleRoles` |
| `FORBIDDEN` em `getJobTitleRoles` → o card não aparece; o resto do detalhe abre | Resposta 403 só em `getJobTitleRoles` |
| Cargo sem perfil → card com "Nenhum perfil definido." e, com `users.jobTitleRoles.update`, **Concluir em Vínculos → Cargos** na largura do card (CARG 07.44); sem a permissão, só o aviso (CARG 07.45; DEC-056 q1) | Cargo sem perfil no mock, com e sem a permissão |
| Com `structures.jobTitles.update` e cargo ativo: card "Inativar cargo" com a explicação do efeito (DEC-031 q2) e **Inativar**, e **Editar cargo** na barra fixa (CARG 07.27) | Usuário com a permissão |
| Cargo inativo: só o card "Reativar cargo"; sem **Inativar cargo** e sem **Editar cargo** em toda a tela (CARG 07.29; DOC-070 q5) | Cargo inativo, com a permissão |
| Sem `structures.jobTitles.update`: sem os cards de ação e sem a barra fixa (CARG 07.30) | Usuário só com a leitura |
| `FORBIDDEN` numa ação → "Sem permissão para esta ação" com "Seu perfil não permite editar ou inativar cargos. Fale com o administrador do SURA." e **Entendi** (CARG 07.35) | Resposta 403 na inativação |
| Carregamento com "Carregando" (CARG 07.31); `JOB_TITLE_NOT_FOUND` → título, texto e **Voltar à lista** da seção 3.2 das Mensagens (CARG 07.32); erro → "Não foi possível carregar o cargo" com **Tentar novamente** (CARG 07.33) | Três respostas simuladas |
| Falha de rede na primeira carga → erro de carregamento (CARG 07.33); na recarga, com o cargo na tela → os dados ficam, com a faixa "Sem internet. Você está vendo os últimos dados carregados." e **Tentar novamente** (CARG 07.34; DEC-096 q3) | `NETWORK_ERROR` na primeira carga e na recarga por foco |
| A falha de `getJobTitleRoles` nunca leva aos estados de erro da tela inteira | `getJobTitle` com sucesso e `getJobTitleRoles` com erro |

## 5. Inativação (D12)

| Regra | Caso de teste |
| --- | --- |
| Confirmação: "Inativar cargo?", a mensagem da seção 6.2 das Mensagens, a caixa "Histórico mantido · dá para reativar depois", **Sim, inativar** e **Manter ativo**; **Manter ativo** não chama o serviço (CARG 07.36) | Abrir e cancelar |
| Enquanto a resposta não chega: ícone de carregamento, "Inativando…" e **Manter ativo** desabilitados, sem segundo envio (CARG 07.37) | Dois toques seguidos |
| Bloqueio: "Este cargo ainda tem {n} colaboradores. …" com `n = details.linkedUsersCount`; forma singular com n = 1 | n = 1 e n = 15 |
| Complemento dos convites só com `details.effects.pendingInvitationsCount` > 0, no plural ou no singular, sem citar o aviso a quem enviou o convite até a SPEC-028 (DEC-031 q4) | 0, 1 e 4 |
| Complemento dos cargos inferiores só com `details.effects.subordinatesCount` > 0; "abaixo do cargo superior dele" com `parentJobTitleId`, "ao topo da hierarquia" sem ele; plural ou singular | 0, 1 e 2, com e sem cargo superior |
| **Ver colaboradores** navega para `/users?jobTitleId={id}`; **Entendi** fecha | Tocar e conferir a rota |
| A lista de usuários aberta com `jobTitleId` aplica o filtro e mostra o chip do cargo | Abrir `/users?jobTitleId=…` |
| `JOB_TITLE_HAS_ACTIVE_SUBORDINATES` não é mais tratado | Busca no código sem ocorrências |
| 503 ou outra falha → pop-up "Não foi possível salvar" com "Não foi possível salvar. Tente novamente. Nada foi alterado e o cargo continua ativo.", **Tentar novamente** (reabre a confirmação) e **Fechar**; recarrega e o cargo continua ativo (CARG 07.40) | Mock com o Serviço de Usuários fora do ar; erro 500 |
| `JOB_TITLE_ALREADY_INACTIVE` → pop-up "Este cargo já foi inativado"; **Ver situação atual** recarrega o detalhe (CARG 07.41) | Cargo inativado por outra pessoa |
| Falha de rede → a confirmação fecha e aparece a faixa "Sem internet. Não foi possível inativar e nada foi alterado.", no topo da tela; o cargo continua ativo; **Tentar novamente** reabre a confirmação (CARG 07.42; D8; DEC-096 q3) | `NETWORK_ERROR` simulado |
| Sucesso → toast "Cargo inativado." no rodapé, que some sozinho, badge inativo e o card "Reativar cargo", sem **Editar cargo** (CARG 07.38) | Cargo sem ocupantes |

## 6. Mock da inativação e dos perfis (D12 e D15)

| Regra | Caso de teste |
| --- | --- |
| Cargo com ocupantes ativos → 409 `JOB_TITLE_HAS_LINKED_USERS` com `details.linkedUsersCount` e `details.effects` (`pendingInvitationsCount` e `subordinatesCount`, presentes mesmo com 0) | Cargo com 3 ocupantes e sem convites |
| Cargo sem ocupantes, com convites ou cargos abaixo → inativa | Cargo com 2 convites e 1 cargo abaixo |
| Ao inativar, cada cargo diretamente abaixo passa ao cargo superior do inativado; com o inativado no topo, passa ao topo | Árvore A > B > C, inativando B; árvore B > C, inativando B |
| Ao inativar, os convites pendentes do cargo ficam zerados | Inativar e consultar as fixtures |
| `status=all` devolve ativos e inativos; omitido devolve só ativos | Duas consultas |
| Cada alteração atualiza `updatedAt` | Editar e conferir |
| Com o interruptor do Serviço de Usuários fora do ar, `getJobTitleRoles` responde 503 `SERVICE_UNAVAILABLE`, como a inativação (D15) | Desligar o interruptor e consultar os perfis de um cargo |
