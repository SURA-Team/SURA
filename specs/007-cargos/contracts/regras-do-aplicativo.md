# Regras do aplicativo: Cargos

**Spec**: [../spec.md](../spec.md) | **Plano**: [../plan.md](../plan.md) | **Data**: 2026-12-03

Regras de apresentação e de montagem de requisições das telas de cargo, com os casos de teste Jest que as provam. O contrato oficial continua em [`docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml`](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml); este arquivo não o substitui. Nenhuma regra abaixo decide o que o servidor decide: unicidade do nome, bloqueio da inativação e contagens vêm sempre do `org-api`.

## 1. Lista: filtro e carga (D5 e D6)

| Regra | Caso de teste |
| --- | --- |
| A lista abre com `status=all`, `sortBy=name`, `sortOrder=asc`, `page=1`, `pageSize=10` | Abrir a lista no modo API e conferir a primeira chamada |
| "Situação": Todas → `all`; Ativas → `active`; Inativas → `inactive` | Escolher cada opção e conferir a requisição |
| O painel "Filtrar cargos" tem só "Situação"; nenhum campo "Setor" | Abrir o painel e conferir os campos |
| "Ver N cargos" usa `totalItems` de `listJobTitles` com a busca e a situação escolhidas e `pageSize=1`; 0 mostra "Ver 0 cargos"; 1 mostra "Ver 1 cargo"; na falha, "Ver cargos" | Quatro respostas simuladas |
| Chip só com "Ativas" ou "Inativas"; **Limpar filtros** e "Limpar" voltam a `status=all` | Aplicar, limpar, conferir o estado e a requisição |
| "Mostrar mais N": N = mínimo entre 10 e o que falta; some na última página | Total 23: "Mostrar mais 10", depois "Mostrar mais 3", depois some |
| "Mostrando X de Y cargos" acumula, sem repetir itens; "cargo" no singular com total 1 | Total 1 e total 23; página seguinte com um item já carregado |
| Falha em "Mostrar mais" mantém os itens e oferece **Tentar novamente** só para a próxima página | Segunda página com erro |
| **Adicionar cargo** fica na barra fixa só para quem tem `JOB_TITLE_FORM_PERMISSIONS`; no estado vazio, dentro do cartão | Usuário com e sem as permissões; lista vazia |
| Busca sem retorno mostra "Nenhum cargo encontrado" com **Limpar busca**, que limpa busca e filtro | Busca sem correspondência |
| Sem `structures.jobTitles.read`, aviso "sem permissão" com **Voltar ao início**, sem busca nem filtros | Usuário sem a permissão |
| Vínculos → Cargos não oferece "Todas" e continua sem `status` por padrão | Teste da tela de Vínculos sem mudança de requisição |

## 2. Card (D7)

| Regra | Caso de teste |
| --- | --- |
| O card mostra nome, badge com texto e descrição; nenhum texto `CAR-`, nenhum setor, nenhuma quantidade de colaboradores | Cargo com `code`, com e sem descrição |
| Nome longo, com emoji ou caracteres não latinos, fica em até duas linhas, sem esconder o badge | Nome de 120 caracteres com emoji |

## 3. Cadastro (D9)

| Regra | Caso de teste |
| --- | --- |
| Mostra "Etapa 1 de 2 · cerca de 1 min" e "Etapa 2 de 2 · última etapa" (VINC 07.3 e 07.4), com a barra de ação fixa | Avançar da etapa Dados para a Revisão |
| Nome vazio ou só com espaços e nenhum perfil impedem o avanço, com a mensagem associada ao campo | Formulário vazio |
| O perfil `admin` não aparece entre as opções | `listRoles` com `admin` |
| Envio: botão "Enviando…" e sem segundo envio enquanto a resposta não chega | Dois toques seguidos |
| `JOB_TITLE_ALREADY_EXISTS` → "Já existe um cargo com este nome no SURA." no campo Nome, sem chamar `replaceJobTitleRoles` | Nome repetido no mock |
| Sucesso → "Cargo cadastrado" com **Ver cargo**, **Voltar à lista** e **Cadastrar outro cargo**; o texto não cita setor nem código | Cadastro completo |
| **Cadastrar outro cargo** reabre o formulário vazio | Tocar e conferir os campos |
| Falha em `replaceJobTitleRoles` → "Perfis não gravados" com **Ir para Vínculos** (`/links/job-titles/{id}`) | Perfis com erro, inclusive `NETWORK_ERROR` |
| Falha de rede em `createJobTitle` → aviso de sem conexão; o formulário mantém o preenchido | `NETWORK_ERROR` simulado |
| Sem as permissões do cadastro → "Sem permissão para esta ação"; `FORBIDDEN` do servidor → pop-up de CARG 07.1 | Usuário sem permissão; resposta 403 |
| Sem rascunho (antes da SPEC-014), **Cancelar** com alterações pede confirmação do descarte | Alterar e cancelar |

## 4. Detalhe (D11 e D13)

| Regra | Caso de teste |
| --- | --- |
| Mostra nome, badge, descrição e "Atualizado em DD/MM/AAAA" de `updatedAt`; nenhum `CAR-`, setor, "Propriedades" ou colaboradores | Cargo completo |
| Sem descrição, a linha não aparece; sem `updatedAt`, a data não aparece | Cargo sem os dois |
| Com `structures.jobTitles.update` e cargo ativo: bloco com **Editar cargo** e **Inativar cargo** e a explicação do efeito | Usuário com a permissão |
| Cargo inativo: sem **Inativar cargo**; com **Reativar cargo** no bloco de ações (DEC-030 q1) | Cargo inativo |
| Sem `structures.jobTitles.update`: o bloco não aparece | Usuário só com a leitura |
| `JOB_TITLE_NOT_FOUND` → "Cargo não encontrado" com **Voltar à lista**; erro → **Tentar novamente**; falha de rede → estado offline | Três respostas simuladas |
| O detalhe não chama o Serviço de Usuários | Espiar as chamadas do mock de usuários ao abrir o detalhe |

## 5. Inativação (D12)

| Regra | Caso de teste |
| --- | --- |
| Confirmação: "Inativar cargo?", a mensagem da seção 6.2 das Mensagens, **Sim, inativar** e **Manter ativo**; **Manter ativo** não chama o serviço | Abrir e cancelar |
| Bloqueio: "Este cargo ainda tem {n} colaboradores. …" com `n = details.linkedUsersCount`; forma singular com n = 1 | n = 1 e n = 15 |
| Complemento dos convites só com `details.effects.pendingInvitationsCount` > 0, no plural ou no singular, sem citar o aviso a quem enviou o convite até a SPEC-028 (DEC-031 q4) | 0, 1 e 4 |
| Complemento dos cargos inferiores só com `details.effects.subordinatesCount` > 0; "abaixo do cargo superior dele" com `parentJobTitleId`, "ao topo da hierarquia" sem ele; plural ou singular | 0, 1 e 2, com e sem cargo superior |
| **Ver colaboradores** navega para `/users?jobTitleId={id}`; **Entendi** fecha | Tocar e conferir a rota |
| A lista de usuários aberta com `jobTitleId` aplica o filtro e mostra o chip do cargo | Abrir `/users?jobTitleId=…` |
| `JOB_TITLE_HAS_ACTIVE_SUBORDINATES` não é mais tratado | Busca no código sem ocorrências |
| 503 → "Não foi possível salvar. Tente novamente.", recarrega e o cargo continua ativo | Mock com o Serviço de Usuários fora do ar |
| `JOB_TITLE_ALREADY_INACTIVE` → recarrega e mostra "Cargo já inativo" | Cargo inativado por outra pessoa |
| Falha de rede → aviso de sem conexão; o cargo não é mostrado como inativo | `NETWORK_ERROR` simulado |
| Sucesso → "Cargo inativado." e badge inativo | Cargo sem ocupantes |

## 6. Mock da inativação (D12)

| Regra | Caso de teste |
| --- | --- |
| Cargo com ocupantes ativos → 409 `JOB_TITLE_HAS_LINKED_USERS` com `details.linkedUsersCount` e `details.effects` (`pendingInvitationsCount` e `subordinatesCount`, presentes mesmo com 0) | Cargo com 3 ocupantes e sem convites |
| Cargo sem ocupantes, com convites ou cargos abaixo → inativa | Cargo com 2 convites e 1 cargo abaixo |
| Ao inativar, cada cargo diretamente abaixo passa ao cargo superior do inativado; com o inativado no topo, passa ao topo | Árvore A > B > C, inativando B; árvore B > C, inativando B |
| Ao inativar, os convites pendentes do cargo ficam zerados | Inativar e consultar as fixtures |
| `status=all` devolve ativos e inativos; omitido devolve só ativos | Duas consultas |
| Cada alteração atualiza `updatedAt` | Editar e conferir |
