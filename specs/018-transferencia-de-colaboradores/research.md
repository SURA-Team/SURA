# Pesquisa: Transferência de colaboradores

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-13

"Aceita de antemão" quer dizer **Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-13)**. As decisões T14 a T18 e C11 são do Tech Lead, de 2026-12-09 (mapa de contrato do G2). A [DEC-075](https://suricatotask.lovable.app/decisoes) é da PO e UX/UI, de 2026-12-09.

## O que já existe

Conferido no código desta branch, que traz a `dev` com a SPEC-005 e a SPEC-013 e a branch da SPEC-009.

| Parte | Situação |
| --- | --- |
| `transferUser` no `users-api` | Pronta: permissão, escopo, travas do ADR-030, destino, histórico, auditoria, invalidação do cache de autorização e responsáveis (SPEC-013 e SPEC-009). Os testes em `test_transfer_contract.py` e `test_UserTransferPropertyManagers.py` já cobrem a maior parte das recusas |
| `listPropertyLinkedUsers` no `org-api` | Pronta, com `search`, `sectorId` e `LinkedUser.jobTitle` (SPEC-009) |
| `transferUser` no aplicativo | Pronta no serviço, real e simulado, com `warnings`; a tela individual é `app/users/[id]/transfer.jsx` |
| Lista de colaboradores da propriedade no aplicativo | Não existe. Só a do setor (`listPropertySectorCollaborators`) |
| "Ver colaboradores" do bloqueio da inativação | Abre `/users` com `propertyId` (`app/properties/[id]/index.jsx`) |
| `pendingInvitationsCount` de `countPropertyUserLinks` | No contrato, sem código. A SPEC-010 entrega (T011 dela) |
| Máscara de dados pessoais | Só no contrato da SPEC-015 (PR #196). O código dela espera o ADR-055 (PR #205) |

## D1. O lote são N chamadas de `transferUser`, em sequência, no aplicativo (T15)

- **Decisão**: o aplicativo chama `transferUser` uma vez por colaborador, uma de cada vez. Não há operação em lote no contrato.
- **Motivo**: já decidido na TASK-DOC-069 e na T15. O resultado por colaborador sai de graça, e a ordem previsível evita duas transferências da mesma propriedade disputarem a lista de responsáveis no `org-api`.
- **Custo por chamada**, pela leitura de `user_transfer_service.py`: até 4 consultas ao `org-api` para o destino, até 2 à árvore de cargos, 1 `check`, 1 do gestor e 1 `apply`; 2 invalidações na Auth API e 1 aviso ao Chat. São de 9 a 12 chamadas internas curtas. Não foi medido.
- **Medição**: a tarefa final mede 10 transferências. Se o envio passar de 60 s, metade do tempo do SC-001, a operação em lote no servidor volta ao Tech Lead.
- **Como desfazer**: acrescentar uma operação em lote ao contrato, sem mudar a atual.

## D2. `expectedLink` em `TransferInput` e 409 `USER_LINK_CHANGED`

- **Achado**: a spec pede que o colaborador já transferido por outra pessoa, entre a abertura da lista e a confirmação, apareça como recusado (casos de borda). Hoje isso não acontece: `transferUser` parte do vínculo atual, seja qual for. Um colaborador que outra pessoa levou da propriedade A para a C seria levado da C para a B por um lote aberto na A. Uma troca de setor feita no meio também seria desfeita em silêncio, contra o FR-004.
- **Decisão (aceita de antemão)**: `TransferInput` ganha `expectedLink`, opcional, com o schema `OfficialLink` que já existe. Se o vínculo atual for outro, a resposta é 409 `USER_LINK_CHANGED`, e nada muda. O lote sempre envia o campo.
- **Ordem**: a conferência vem logo depois da de `TRANSFER_SAME_DESTINATION`. Assim, a repetição de uma transferência que já foi feita é reconhecida (D7). As duas respostas saem antes do alcance, como hoje a de `TRANSFER_SAME_DESTINATION`. A permissão já foi conferida.
- **Motivo**: a regra fica no servidor (princípio VIII), com um campo opcional e um código que só aparece para quem o envia.
- **Alternativa descartada**: reler a lista antes de enviar. Deixa a mesma janela aberta durante o lote e põe a regra no aplicativo.
- **Como desfazer**: o aplicativo deixa de enviar o campo. Enquanto o app não está publicado, o campo também pode sair do contrato.
- **Campo inválido (decidido na implementação, Tech Lead, aceita de antemão no modo direto, 2026-12-14)**: qualquer erro dentro de `expectedLink` responde 400 com `details.field: expectedLink`. Motivo: `sectorId` e `jobTitleId` sozinhos querem dizer que o destino não tem o setor ou o cargo (D8). Como desfazer: usar `OfficialLinkInput` direto em `api/transfer.py`.
- **Mudança entre a leitura e a gravação (idem)**: responde `USER_INVALID_STATE`, que a gravação já usava, e nada muda. Motivo: a D8 trata os dois códigos como `linkChanged`. Como desfazer: traduzir o erro no serviço quando o campo vier no corpo.
- **Efeito na spec**: o FR-016 diz que o contrato público de Usuários não muda. Vai na lista de ajustes do [plan.md](plan.md#ajustes-do-specmd).

## D3. Dados pessoais na resposta de `transferUser` (ADR-055, item 1)

- **Decisão**: a resposta segue a regra de `getUser`. Quem tem `users.personalData.read` recebe os campos completos; os demais, os mascarados.
- **Schemas**: `TransferEnvelope.data` continua em `User`. Os campos `maskedCpf`, `maskedEmail` e `maskedPhone` e o `email` fora dos obrigatórios são da SPEC-015, dona de `User`. Esta spec não os copia.
- **Conflito com a SPEC-015**: ela aponta `TransferEnvelope.data` para `UserWithEmail`, que exige o e-mail. Ficaria contra o ADR-055. Vale `User`. O contrato daqui muda a mesma linha, para o Git acusar o conflito em vez de juntar as duas versões em silêncio.
- **Ordem de merge**: #205 (ADR), #196 (SPEC-015) e #198 (esta). **Aceita de antemão.**
- **Código**: a T009 da SPEC-015 faz `api/transfer.py` pedir o dado completo de forma explícita, e a T003 dela tem um teste que exige o e-mail completo na transferência. Esta spec troca os dois.
- **No aplicativo**: nem a tela individual nem o lote usam `email`, `cpf` ou `phone` da resposta.

## D4. Fonte da lista e permissões (T14)

- **Decisão**: a tela usa `listPropertyLinkedUsers`, em páginas de 10, com "Mostrar mais", como as outras listas. Exige `structures.properties.read`, `users.links.read` e `users.users.transfer` para a propriedade. Sem uma delas, mostra o PROP 18.08.
- **"M"** é o `totalItems` da consulta sem `search`. A busca não o altera. A seleção é guardada por `id`, com nome, setor e cargo, e sobrevive à paginação e à busca.
- **Busca**: só no nome (SPEC-009). Quem está em cadastro pendente e ainda não tem nome não é achado. O limite foi aceito no conflito 10 do mapa.
- **Situação**: `LinkedUser` não traz a situação, e nenhum requisito pede que ela apareça. Fica fora, até a conferência com o PROP 18.01 (veja [Figma](#figma)).
- **Cargo ausente**: `jobTitle` é omitido quando o cargo não existe mais em Estrutura. Sem ele não há corpo válido para `transferUser`: o colaborador é recusado pelo motivo do cargo, sem chamada.

## D5. Convites pendentes: só a contagem (T18 e DEC-075 q2)

- **Achado**: o aplicativo não tem de onde tirar a contagem. `countPropertyUserLinks` é interna. `getPropertyInactivationImpact`, da SPEC-010, devolve o número, mas exige `structures.properties.update`. `listInvitations` só traz os convites de quem pergunta.
- **Decisão (aceita de antemão)**: `listPropertyLinkedUsers` ganha `pendingInvitationsCount`, opcional, só na primeira página, sem `sectorId` e sem `search`. O `org-api` usa `countPropertyUserLinks`. Se a contagem falhar, o campo é omitido, e a lista continua.
- **Motivo**: a tela já faz essa chamada, com as mesmas permissões. O limite à primeira página evita uma chamada interna a mais por página e por letra digitada.
- **Nomes**: não são listados. Se o PROP 18.01 mostrar cada convite, a fonte possível é `listUsers` com `propertyId` e `status=pendingInvitation`, da SPEC-015, que exige `users.users.read` e mascara o e-mail. Isso volta ao Tech Lead como ajuste do plano.
- **Dependência**: PR #189 (SPEC-010), T011 e T015 dela.
- **Como desfazer**: deixar de devolver o campo. O aplicativo esconde o bloco quando ele falta.

## D6. Propriedades de destino: `listProperties`

- **Decisão (aceita de antemão)**: a lista de destino vem de `listProperties`, que já devolve só as ativas e já tem busca e paginação. A propriedade atual aparece desabilitada.
- **Escopo**: com `users.users.transfer` só com escopo, origem e destino precisam estar na propriedade de quem transfere (ADR-030). Não existe outra propriedade possível. O aplicativo mostra o PROP 18.17 sem consultar a lista, e o servidor continua recusando.
- **`getUserTransferOptions` (SPEC-019) não é reaproveitada**: ela é por usuário, recusa pela situação e pelas travas daquele usuário, e monta setores e cargos que o lote não escolhe. O lote precisaria de uma chamada por selecionado para obter a mesma lista de propriedades. Também criaria dependência do PR #199.
- **`getPropertySector` não é usada** (T17): a DEC-075 q3 decidiu mostrar a recusa no resultado, sem conferir antes.
- **Como desfazer**: trocar a função que busca os destinos. A tela não muda.

## D7. Execução, interrupção e nova tentativa

Decisão aceita de antemão, sobre a T15 e a DEC-075 q1 e q3.

1. O primeiro toque em confirmar trava o botão e muda o estado para "enviando". Um segundo início é ignorado.
2. Cada colaborador termina como **transferido**, **recusado** ou **não processado**.
3. Uma recusa (400, 403, 404 ou 409) não para o lote.
4. Uma falha de rede, de tempo ou de serviço (sem resposta, 429 ou 5xx) para o lote. O colaborador da vez e os seguintes ficam não processados. É o que pede o cenário 3.2, que junta falha de rede e de serviço.
5. O colaborador da vez pode ter sido transferido sem a resposta chegar. Ele fica marcado como **sem resposta**.
6. "Tentar novamente" reenvia só os recusados e os não processados. Os transferidos ficam de fora e continuam no resultado.
7. `TRANSFER_SAME_DESTINATION` conta como transferido quando o colaborador estava sem resposta. No primeiro envio, é recusa: ele já estava no destino, e esta pessoa não o transferiu (cenário 2.2).
8. Durante o envio, voltar não sai da tela. Se o aplicativo for encerrado, o que já foi feito continua feito, e a lista mostra quem falta.

**Motivo**: o servidor grava cada transferência sozinha. O aplicativo não pode afirmar o que não sabe. **Como desfazer**: as regras ficam num módulo puro, sem tela.

## D8. Recusas e o que a tela diz

A coluna "motivo" é a chave usada no código. Os textos que os frames não trazem foram decididos na DEC-109 q1 (2026-12-14) e estão no [plan.md](plan.md#pendências).

| Resposta | Motivo |
| --- | --- |
| 400, `details.field` `sectorId` | `sectorMissing`: o destino não tem o setor (DEC-075 q3) |
| 400, `details.field` `jobTitleId`, ou `jobTitle` ausente na lista | `jobTitleMissing`: o destino não tem o cargo (DEC-075 q3) |
| 400, `details.field` `propertyId` | `destinationUnavailable` |
| 403 | `outOfReach` |
| 404, `USER_ALREADY_INACTIVE` | `notAvailable`: não está mais ativo na propriedade |
| `USER_LINK_CHANGED`, `USER_INVALID_STATE` | `linkChanged`: mudou desde que a lista foi aberta. O servidor também usa `USER_INVALID_STATE` quando algo muda entre a validação e a gravação |
| `TRANSFER_SAME_DESTINATION`, no primeiro envio | `alreadyThere` |
| `USER_IS_LAST_PROPERTY_MANAGER` | `lastManager`, com a orientação de transferir individualmente (T16) |
| `USER_IS_PRIMARY_PROPERTY_MANAGER` | `primaryManager`, com a mesma orientação (T16) |
| Outro 4xx | `generic` |

`warnings` com `PROPERTY_MANAGERS_LIMIT_REACHED` não é recusa: o colaborador foi transferido, e o aviso é informativo (T16). O lote nunca envia `roles`, porque o cargo não muda, nem `primaryManagers`.

## D9. Uma rota, com as etapas num redutor

- **Decisão (aceita de antemão)**: uma rota, `app/properties/[id]/collaborators.jsx`, com as etapas lista, destino, envio e resultado. O estado fica num `useReducer`, no hook `use-collaborator-transfer.js`.
- **Motivo**: a seleção, o destino e o resultado atravessam as etapas. Com rotas separadas, seria preciso um estado global ou passar a seleção por parâmetro. "Voltar" passa pela etapa anterior com `useHardwareBack`, que já existe.
- **Como desfazer**: cada etapa é um componente próprio e pode virar rota.

## D10. Entrada pelo bloqueio da inativação (DEC-075 q6)

"Ver colaboradores" do bloqueio da propriedade passa de `/users?propertyId=` para `/properties/{id}/collaborators`. Os bloqueios de setor e de cargo não mudam. A SPEC-010 (T067 e T069 dela) mexe no mesmo pop-up: a segunda a entrar mantém este destino.

## D11. Modo simulado

`properties-service.mock.js` ganha `listPropertyLinkedUsers`, com os mesmos critérios do contrato, sobre os usuários do mock. `users-service.mock.js` passa a conferir `expectedLink`, na mesma ordem do servidor. A fixture ganha os casos do lote que faltarem: setor ausente no destino e cargo igual ou superior ao de quem transfere.

## D12. Precisões da implementação no aplicativo

**Decisão** (Tech Lead, aceita de antemão no modo direto, 2026-12-14). Nenhuma muda regra nem contrato:

| Precisão | Motivo | Como desfazer |
| --- | --- | --- |
| "Transferindo N de M" conta só quem já teve resposta | 100% antes do fim seria falso | Contar o da vez em `TransferBatchProgress` |
| Se a tela sair no meio, a transferência da vez termina e as próximas não começam | Ninguém veria o resultado | Retirar o `stop` do hook |
| Cada escolha de destino, ou cada resultado, é enviado uma vez só | Barra o toque duplo e ainda deixa reenviar a mesma seleção | `send`, em `use-collaborator-transfer.js` |
| Na volta à lista, continuam marcados só os que ficaram iguais. Quem mudou, ou ficou sem resposta, precisa ser conferido e marcado de novo | O vínculo guardado na seleção pode ter mudado | `selectionAfterBatch` |
| "Escolher outro destino" mantém todas as pessoas. Se alguma mudou desde que a lista abriu, o botão leva à lista recarregada | Outro destino daria a mesma recusa | `onChangeDestination`, na tela |
| Na nova tentativa, quem parou o lote vai por último | Uma falha que se repete não impede os outros | `sendingOrder`, no executor |
| Quem ficou sem resposta e recebe `USER_INVALID_STATE` na nova tentativa continua sem resposta | A primeira chamada ainda pode estar terminando no servidor | Retirar `isStillFinishing` |
| Tempo esgotado usa o texto de serviço indisponível, e não o de falta de internet | A conexão está de pé; quem demorou foi o serviço | `hasLostConnection` |
| Sem permissão, nem o nome da propriedade é consultado, e o PROP 18.08 aparece sem ele | A D4 manda não consultar nada | `blockedPhase`, na tela |

## Figma

Os frames da página foram abertos pelo MCP do Figma em 2026-12-14 (T002): PROP 18.01 a 18.26 e a nota da UX/UI. Respostas às cinco perguntas do planejamento:

| Pergunta | Resposta | Efeito |
| --- | --- | --- |
| 1. O PROP 18.01 mostra cada convite ou só a quantidade (D5)? | Os dois: "Convites pendentes (2)", o aviso e uma linha por convite, com e-mail, cargo, setor e "Convite pendente" | Muda a D5: veja [plan.md, Pendências](plan.md#pendências). A contagem e o aviso seguem como planejados |
| 2. A lista mostra a situação do colaborador (D4)? | Não. Mostra nome, cargo e setor | D4 mantida |
| 3. Quais motivos os PROP 18.21 e 18.23 trazem (D8)? | Só o do setor: "O setor Recepção não existe no destino." | D8 mantida. O texto é o da DEC-109 q1, que é a decisão registrada; a diferença vai à UX/UI na descrição do PR |
| 4. O PROP 18.22 tem "Tentar novamente" (D7)? | Sim, com a quantidade: "Tentar novamente (1)". O motivo de quem não foi é "Não foi transferido: a internet caiu antes." | D7 mantida |
| 5. O PROP 18.19 mostra o andamento por colaborador ou só um indicador? | Só um indicador: "Transferindo 1 de 2…", a porcentagem e "Não feche esta tela. Os colaboradores são transferidos um por vez." | D7 mantida |

O que mais os frames trazem:

- **PROP 18.23**: o botão principal é "Escolher outro destino", e não "Tentar novamente", porque ninguém foi transferido.
- **PROP 18.12**: sem destino escolhido, "Transferir (2)" aparece ativo. O avanço só acontece com destino (cenário 1.3).
- **PROP 18.11**: a propriedade atual aparece desabilitada, com "atual" ao lado do nome, como na D6.
- **PROP 18.25 e 18.26**: a escolha do destino ganhou os frames de serviço indisponível e sem conexão (DEC-075 q5).
- **"Selecionar todos"** já saiu dos frames (DEC-075 q4).
