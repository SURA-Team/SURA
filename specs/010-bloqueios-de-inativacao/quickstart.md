# Guia de validação: Bloqueios de inativação e cancelamento de convites

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Casos**: [contracts/casos-de-teste.md](contracts/casos-de-teste.md)

Como conferir, de ponta a ponta, que a entrega cumpre a spec. Os resultados esperados de cada caso estão na tabela de casos de teste. Aqui ficam só os passos.

## Pré-requisitos

- Ambiente local do [ADR-022 — Ambiente de desenvolvimento local](../../docs/02-arquitetura/adrs/ADR-022-ambiente-de-desenvolvimento-local.md), com o Docker Compose de `infra/` e os serviços `auth-api`, `users-api` e `org-api` rodando, conforme o [README da raiz](../../README.md). Em `local`, o token de serviço não é exigido (ADR-031).
- Migrações aplicadas: `alembic upgrade head` no `users-api`, que inclui a `user033a`.
- Python 3.12 com as dependências de cada serviço, e Node com as dependências de `apps/mobile`.

## 1. Testes automatizados

```bash
python -m pytest services/users-api
python -m pytest services/org-api
npm --prefix apps/mobile test
```

Esperado: tudo verde. Os testes de integração rodam quando `USERS_TEST_POSTGRES_URL` e `ORG_TEST_POSTGRES_URL` estão configuradas.

## 2. Massa local

Com o `admin` da carga local:

1. Cadastre ou escolha uma propriedade `P1` do tipo `hotel`, com o setor `S1` no tipo e o cargo `C1` na lista de `S1`.
2. Convide dois funcionários para `P1` / `S1` / `C1` por `inviteUser`. Deixe um em `invited` e expire o outro, ajustando `invitation_expires_at` no banco local.
3. Crie um setor `S2` fora de qualquer tipo, com os cargos `C2` e `C3` na lista.
4. Crie um cargo `C4` com `C5` abaixo dele, e `C4` abaixo de `C6`.

## 3. Bloqueios e consulta prévia

Para cada operação da tabela "Impedimentos e efeitos por operação" do [modelo de dados](data-model.md):

1. Chame a consulta prévia: por exemplo, `GET /api/v1/properties/P1/inactivation-impact`.
2. Chame a ação, com o `If-Match` quando a operação exigir.

Esperado:
- Com um colaborador ativo em `P1`: a consulta prévia devolve `blocked: true`, e a ação, 409 com o mesmo `details`.
- Sem o colaborador: a consulta prévia devolve `blocked: false`, com `effects.pendingInvitationsCount: 2`, e a ação é concluída, com `effects.cancelledInvitationsCount: 2` na resposta 200.
- `S2` inativado: a lista de cargos de `S2` fica vazia, e `effects.removedJobTitlesCount` era 2.
- `C4` inativado: `C5` passa a ter `C6` como superior.

## 4. Convites cancelados

Depois da inativação de `P1` no passo 3:

1. Consulte `listInvitations`. Os dois convites saem da lista, que só traz os pendentes, e `getUser` mostra cada convidado como `invitation_cancelled`.
2. No banco do `users-api`, confira em `invitation_cancellations` os campos `reason = property_inactivated`, `origin_operation = inactivateProperty`, `origin_resource_id = P1` e a mesma `operation_key` nos dois registros.
3. Repita a inativação depois de reativar `P1`. Esperado: nenhum convite novo cancelado (caso de borda).

## 5. Falhas entre serviços

1. Com o `users-api` parado, tente inativar um setor sem tipo. Esperado: 503 `SERVICE_UNAVAILABLE`, setor ativo, lista de cargos intacta.
2. Com o `users-api` parado, acrescente um setor ao tipo `hotel` sem retirar nenhum. Esperado: concluído (D10).
3. Com a Auth API parada, inative uma propriedade com convites. Esperado: 503, propriedade ativa, convites ainda pendentes.
4. Pelo Toxiproxy do Docker Compose (`infra/compose/mocks/toxiproxy.json`), acrescente latência acima de 15 s à rota do `users-api` e inative uma propriedade com convites. Esperado: 503, e uma nova tentativa sem a latência conclui a operação sem cancelar duas vezes.

## 6. Aplicativo

Rode o aplicativo apontando para o ambiente local (`apps/mobile/README.md`) e repita, pelas telas, as cinco confirmações: inativar propriedade, setor e cargo, retirar setor do tipo e retirar cargo do setor. Depois repita no modo de mock.

Esperado:
- A confirmação mostra a quantidade de convites que serão cancelados e não diz que quem convidou será avisado.
- A confirmação do setor mostra os cargos que saem da lista.
- Depois de concluir com convites, o aviso de sucesso mostra quantos foram cancelados, igual a `effects.cancelledInvitationsCount` da resposta.
- Com o `users-api` parado, a ação mostra a tela de serviço indisponível, com **Tentar novamente** e **Fechar**.
- Com bloqueio, o pop-up de bloqueio aparece direto.
- Com a consulta prévia falhando, a confirmação não abre, e a tela segue o padrão do 10.05, com **Tentar novamente** e **Fechar** (FR-018 e DEC-083 q1).

Registre na descrição do PR, tela por tela, o resultado da conferência com os frames do Figma (AGENTS.md, Spec-Driven Development, regra 8).
