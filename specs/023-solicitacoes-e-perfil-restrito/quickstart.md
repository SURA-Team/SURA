# Guia de validação: Solicitações de conversa e perfil restrito

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-04

Roteiro para conferir a entrega de ponta a ponta. As rotas, os campos e as respostas estão no [Contrato OpenAPI de Chat](../../docs/04-contratos/openapi/chat.openapi.yaml) e no [Contrato OpenAPI de Usuários](../../docs/04-contratos/openapi/usuarios.openapi.yaml); os estados e as transições, no [modelo de dados](data-model.md).

## Pré-requisitos

- O ambiente da [SPEC-022](../022-conversas/quickstart.md) e o envio de mensagens da [SPEC-024](../024-mensagens-em-tempo-real/quickstart.md) funcionando nesta branch ([pesquisa, R13](research.md#r13-dependências-e-ordem-do-trabalho)).
- O catálogo do Chat registrado de novo (`chat-api-catalogo` no Compose), com as duas permissões novas.
- Node para o aplicativo e para o `@redocly/cli`.

## 1. Contratos

```bash
npx @redocly/cli lint chat
npx @redocly/cli lint usuarios
```

Resultado esperado: sem erro nos dois contratos.

## 2. Testes automatizados

```bash
python -m ruff check services/chat-api/src services/chat-api/tests
python -m pytest services/chat-api
python -m ruff check services/users-api/src services/users-api/tests
python -m pytest services/users-api
```

No aplicativo, dentro de `apps/mobile/`:

```bash
npm test
npm run lint
npx tsc --noEmit
```

Resultado esperado: tudo verde, inclusive os testes de contrato das seis operações novas e das alteradas, os unitários das transições de `request_status`, de `can_publish` com perfil restrito e de `request_effect`, e os de integração do envio gravando o estado na mesma transação.

## 3. Validação manual no ambiente local

Entre pelo gateway (`http://localhost:8080/api/v1`) com colaboradores ativos:

- **R**, do RH, com um perfil que tem `chat.restrictedProfile.apply`, lotado na Sede;
- **G**, gerente, com `chat.restrictedProfiles.contact`, lotado num hotel;
- **A** e **B**, sem nenhuma das duas, **A** num hotel e **B** na Sede.

Configure os perfis em Vínculos → Perfis.

| Passo | Ação | Esperado | Cenário |
| --- | --- | --- | --- |
| Solicitação nova | **A** abre conversa com **B** e envia "Olá" | Para **B**: a conversa em `GET /chat/conversation-requests`, fora de `GET /chat/conversations`, e `pendingCount: 1` no resumo | 1.1, 5.1 (efeito `requestOpened`) |
| Mais mensagens | **A** envia mais duas | Efeito `requestQuiet` nas duas; `pendingCount` continua 1 | 5.2, SC-003 |
| Aceitar | **B** chama `POST /chat/conversation-requests/{id}/accept` | 204; a conversa em `GET /chat/conversations` de **B** | 1.2 |
| Excluir e reabrir | Repita com **G** e **B**; **B** exclui; **G** envia de novo | Depois de excluir, a conversa some das duas pastas de **B**; depois da mensagem, volta a `inbox`, com efeito `requestOpened` | 1.3, 1.4 |
| Arquivar | **B** arquiva a solicitação de outro colega, que envia de novo | A conversa em `folder=archived`, efeito `requestQuiet`, fora do resumo | 1.5, 5.3 |
| Grupo | **A** cria grupo com **B** e envia mensagem | O grupo em `GET /chat/conversations` de **B**, sem passar por Solicitações | 1.6 |
| Busca da pessoa restrita | **A** chama `GET /chat/directory?search=<parte do nome de R>` | **R** aparece, com `contactRestricted: true` | 2.1 |
| Sem permissão | **A** chama `POST /chat/direct-conversations` com **R** | 403 `FORBIDDEN`, `requiredPermission: chat.restrictedProfiles.contact`; nada criado | 2.2 |
| Sede sem permissão | **B** (Sede) faz o mesmo | 403, igual a **A** | 2.4 |
| Com permissão | **G** abre conversa com **R** e envia | 201; a conversa em Solicitações de **R** | 2.3 |
| Restrita inicia | **R** abre conversa com **A** e envia; **A** responde | **A** recebe em Solicitações; a resposta de **A** é aceita (201), sem 403 | 2.5 |
| Permissão retirada | Tire `chat.restrictedProfiles.contact` do perfil de **G**; **G** tenta abrir conversa nova com outra pessoa restrita | 403 na requisição seguinte | 2.6, FR-013 |
| Busca para grupo | **A** chama `GET /chat/directory?excludeRestricted=true&search=<R>` | **R** não aparece | 4.1 |
| Grupo pela API | **A** chama `POST .../participants` com **R** num grupo de que é dono | 403 `FORBIDDEN`; ninguém adicionado. Com **G** como dono: 204 | 4.1, 4.2 |
| Canal manual | Com `chat.channels.create` nos perfis de **A** e **G**, **A** chama `POST /chat/channels` com **R** e, num canal sem ela, `POST .../participants` com **R**; depois **G** faz o mesmo | Para **A**, 403 `FORBIDDEN` nos dois, sem criar nem adicionar. Para **G**, 201 e 204 | 4.7, 4.8 |
| Passa a ser restrita | Com conversa aceita entre **A** e **B**, dê `chat.restrictedProfile.apply` ao perfil de **B** | Para **A**: histórico visível, `canPublish` falso, `publishRestriction: restrictedCounterpart`, envio 403. Para **B**: `canAuthorizeContinuation: true` | 4.3 |
| Autorizar | **B** chama `POST /chat/conversations/{id}/continuation` | 204; **A** volta a enviar | 4.4 |
| Escrever autoriza | Repita o passo anterior em outra conversa, e **B** envia uma mensagem em vez de autorizar | **A** volta a enviar | 4.5 |
| Aceitar autoriza | **G** envia uma solicitação a **R**; **R** aceita sem responder; tire `chat.restrictedProfiles.contact` do perfil de **G** | **G** continua enviando nessa conversa | 4.6 |
| Filtro e busca | Com solicitações de **A** (hotel) e **B** (Sede) para **R**, chame `GET /chat/conversation-requests?propertyType=headquarters` e `?search=<parte do nome de A>` | Só **B** no filtro; só **A** na busca; combinados sem resultado, lista vazia | 3.1 a 3.3 |
| Remetente inativo | Inative **A** com uma solicitação pendente para **R** | A solicitação continua, com `sender.status: inactive`; **R** aceita, mas não escreve (`readOnly`) | Casos de borda |

O push (cenários 5.1 a 5.3) e o "entregue" (cenários 5.4 e 5.5) de ponta a ponta são conferidos pela SPEC-028 e pela SPEC-025. Aqui, confira o efeito devolvido pelo caso de uso de envio nos testes de integração e o `requestStatus` de quem recebe.

## 4. Aplicativo

Com o mock de cliente e depois com o backend local, percorra os frames CHAT 23.01 a 23.21 da tabela de estados da spec: contador na lista principal, Solicitações com busca e filtro, solicitação aberta com as confirmações, Solicitações Arquivadas, aviso da pessoa restrita, conversa só leitura com a ação de autorizar, escolha de participantes do grupo sem a pessoa restrita, e os estados sem conexão e de erro.

Por último, meça o SC-002: com 50 solicitações para a mesma pessoa, de remetentes da Sede e de hotéis, cronometre quanto se leva para achar uma solicitação pela busca e pelo filtro. Resultado esperado: menos de 15 segundos. Registre o tempo na descrição do PR.
