# Regras do aplicativo: Setores

**Spec**: [../spec.md](../spec.md) | **Plano**: [../plan.md](../plan.md) | **Data**: 2026-12-03

Regras de apresentação e de montagem de requisições das telas de setor, com os casos de teste Jest que as provam. O contrato oficial continua em [`docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml`](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml); este arquivo não o substitui. Nenhuma regra abaixo decide o que o servidor decide: unicidade do nome, bloqueio da inativação e contagens vêm sempre do `org-api`.

## 1. Filtros, ordem e carga da lista (D6 e D7)

| Regra | Caso de teste |
| --- | --- |
| A lista abre com `status=all`, `sortBy=name`, `sortOrder=asc`, `page=1`, `pageSize=10` | Abrir a lista no modo API e conferir a primeira chamada |
| "Tipo de propriedade" = Hotel envia `presence=hotels`; Sede, `presence=headquarters`; "Todos os tipos" omite `presence` | Escolher cada opção e conferir a requisição |
| "Tipo de setor" lista os `types` de `getSectorFormOptions`, com "Todos os tipos" antes | Mock com tipos diferentes das fixtures aparece no painel |
| "Situação": Todas → `all`; Ativas → `active`; Inativas → `inactive` | Escolher cada opção e conferir a requisição |
| "Ver N setores" usa `totalItems` de `listSectors` com os filtros escolhidos; 0 mostra "Ver 0 setores"; na falha, "Ver setores"; 1 mostra "Ver 1 setor" | Três respostas simuladas |
| "Limpar" volta a `presence` e `type` vazios e `status=all` | Aplicar filtros, limpar, conferir o estado |
| "Mostrar mais N": N = mínimo entre 10 e o que falta; some na última página | Total 23: "Mostrar mais 10", depois "Mostrar mais 3", depois some |
| "Mostrando X de Y setores" acumula; "setor" no singular com total 1 | Total 1 e total 23 |
| Total acima da lista: "N setores"; com busca ou filtro, "N setores encontrados" | Com e sem filtro |
| "Ordenar: Nome" troca com "Ordenar: Data", a seta inverte a direção, e os dois recomeçam a carga da página 1 | Trocar, inverter e conferir `sortBy`, `sortOrder` e `page` |
| Vínculos → Setores não oferece "Todas" e continua sem `status` por padrão | Teste da tela de Vínculos sem mudança de requisição |

## 2. Painel de presença e cards (D8)

| Regra | Caso de teste |
| --- | --- |
| Com `max` nulo, as barras ficam vazias, sem número e sem "Maior alcance"; nenhum texto contém "null" | Mock com o Serviço de Usuários fora do ar, métrica Colaboradores |
| O painel não aparece nos estados vazio, sem resultados e erro | Três estados |
| `collaboratorsCount` nulo esconde o indicador no card | Card com `null` |
| Nenhuma tela de setor mostra `SET-` | Lista, detalhe, cadastro e edição renderizados |

## 3. Confirmação e bloqueio da inativação (D15)

| Regra | Caso de teste |
| --- | --- |
| Confirmação: mensagem da seção 5.2 das Mensagens, mais "{n} cargos saem da lista deste setor e continuam ativos nos demais." com n > 1; forma singular com n = 1; sem complemento com n = 0 ou com a lista de cargos sem carregar | n = 0, 1, 3 e lista com erro |
| Bloqueio: "Este setor ainda está vinculado ao tipo {tipos}." com os tipos de `details.propertyTypes`: Hotel, Sede ou "Hotel e Sede" | `[hotel]`, `[headquarters]`, `[hotel, headquarters]` |
| Complemento dos convites só com `details.effects.pendingInvitationsCount` > 0, no plural ou no singular | 0, 1 e 4 |
| **Ver colaboradores** navega para `/users?sectorId={id}` | Tocar e conferir a rota |
| A lista de usuários aberta com `sectorId` aplica o filtro e mostra o chip do setor | Abrir `/users?sectorId=…` |
| 503 mostra "Não foi possível salvar. Tente novamente.", recarrega e o setor continua ativo | Mock com o Serviço de Usuários fora do ar |
| Falha de rede mostra o aviso de sem conexão e não recarrega como inativado | `NETWORK_ERROR` simulado |

## 4. Mock da inativação (D15)

| Regra | Caso de teste |
| --- | --- |
| Setor vinculado a algum tipo → 409 `SECTOR_HAS_LINKED_USERS` com `details.propertyTypes` e `details.effects.pendingInvitationsCount` (presente mesmo com 0) | Setor em Hotel, sem convites |
| Setor sem tipo, com colaboradores, convites ou cargos → inativa | Setor sem tipo com cargos e convites |
| Ao inativar, os cargos saem da lista do setor e continuam ativos e nos demais setores | Cargo em dois setores |
| Ao inativar, os convites pendentes do setor são cancelados | Convite pendente do setor passa a cancelado |

## 5. Edição (D16)

| Regra | Caso de teste |
| --- | --- |
| "Antes de confirmar" aparece só se o nome, sem espaços nas pontas, mudou | Só tipo: salva direto; nome com espaço a mais no fim: salva direto; nome novo: pop-up |
| **Cancelar** no pop-up não envia nada | Conferir que `updateSector` não foi chamado |
| 412: "Ver alterações" lista só os campos em que a versão aberta e a atual diferem, com o valor anterior e o novo | Outra pessoa mudou o tipo |
| "Descartar minhas alterações" fica com a versão atual | Formulário passa aos valores atuais |
| "Revisar sobre a versão atual" mantém as mudanças do colaborador sobre a atual, destaca os campos em conflito e salva com o `ETag` novo | Os dois mudaram o nome |

## 6. Cadastro (D12 e D13)

| Regra | Caso de teste |
| --- | --- |
| "Etapa 1 de 2 · cerca de 2 min" e "Etapa 2 de 2 · cerca de 2 min" | As duas etapas |
| O cadastro de cargo não mostra o texto de progresso nem a barra fixa | Tela de cadastro de cargo sem mudança |
| A confirmação tem **Vincular a propriedades** (`/links/properties`), **Ver setor** (`/sectors/{id}`) e **Cadastrar outro setor** (formulário vazio, na etapa 1) | Tocar em cada uma |
| A requisição de cadastro tem só `name` e `type` | Conferir o corpo |
| **Cancelar** sai sem pop-up e sem guardar rascunho, com ou sem campos preenchidos (FR-008; DEC-099 q2) | Preencher, cancelar e reabrir: formulário vazio |

## 7. Exportação (D2 e D10)

| Regra | Caso de teste |
| --- | --- |
| O relatório envia `status`, `search`, `presence` e `type` da lista aplicada, sem `page`, `pageSize`, `sortBy` e `sortOrder` | Lista filtrada e ordenada Z–A |
| Durante a geração, o botão mostra "Gerando relatório…" e fica bloqueado | Exportação pendente |
| Na falha, a mensagem da seção 5.3 das Mensagens tem "Tentar novamente", que repete a exportação com os mesmos filtros | Falha e nova tentativa |
| A requisição usa o cabeçalho `Authorization`, sem token na URL | Teste do serviço no modo API |
