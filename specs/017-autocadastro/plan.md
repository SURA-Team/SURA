# Plano de implementação: Autocadastro no primeiro acesso

**Branch da spec**: `feat/SPEC-017-autocadastro` | **Data**: 2026-12-10 | **Spec**: [spec.md](spec.md)

**Entrada**: especificação da funcionalidade em `specs/017-autocadastro/spec.md` (passada da PO de 2026-12-10, commit `eff4c9f5`).

**Observação**: este arquivo é do Tech Lead (ADR-039, item 4). Escrito no modo direto em 2026-12-10: as decisões técnicas de mão dupla que faltavam estão em [Decisões do plano](#decisões-do-plano), aceitas de antemão pelo Tech Lead.

## Resumo

O autocadastro já existe no `users-api` (TASK-USER-021) e no app (TASK-USER-022). Esta spec leva o app aos frames USR 17.01 a 17.22 e fecha três lacunas de servidor que a spec expõe:

1. **Limite de recusas por CPF em uso** ([ADR-057](../../docs/02-arquitetura/adrs/ADR-057-cpf-ja-em-uso-e-limite-de-tentativas.md), FR-015): contador no banco do `users-api` e resposta 429 `USER_CPF_ATTEMPTS_EXCEEDED`.
2. **Vários campos recusados** (FR-002, USR 17.06): `details.fields` no `VALIDATION_ERROR` de `completeMyRegistration`.
3. **Situação da foto** (FR-010, USR 17.21): `photoStatus` nas respostas do próprio perfil, consultado no Serviço de Arquivos.

No app: textos e estados dos frames, `DEC-074` (sem "Já tenho conta — Entrar", sem "E-mail de acesso", sem termos, sem rascunho), `DEC-062` q1 (texto do CEP), aviso do USR 17.22, foto recusada no envio (USR 17.16) e pop-up de foto recusada ao abrir o app (USR 17.21).

A spec diz, em "Referências do acervo", que não pede mudança de contrato nem de backend; as premissas e o FR-015 já dizem o contrário. Vale o que este plano descreve, e o ajuste do texto vai à PO (relatório do planejamento).

## Contexto técnico

**Linguagem e versão**: Python 3.12 (`users-api`); JavaScript com React Native e Expo SDK 58 (`apps/mobile`).

**Dependências principais**: FastAPI, SQLAlchemy, Alembic, httpx e `sura-common` no `users-api`; `expo-image-picker`, `expo-file-system` e `expo-router` no app. Nenhuma dependência nova.

**Armazenamento**: PostgreSQL do `users-api` (ADR-001): duas colunas novas na tabela `users` ([data-model.md](data-model.md)). Nada novo no Redis. No aparelho, só a marca de aviso visto (FR-010).

**Testes**: pytest em `services/users-api/tests/unit`, `tests/contract` e `tests/integration`; Jest (`jest-expo`) em `apps/mobile`, com o mock de cliente (`EXPO_PUBLIC_USE_MOCKS=true`).

**Plataforma alvo**: `users-api` em contêiner gerenciado (ADR-002); app Android, iOS e web.

**Partes afetadas**: `services/users-api`, `apps/mobile`, `docs/04-contratos/openapi/usuarios.openapi.yaml` e `docs/04-contratos/openapi/arquivos.openapi.yaml` (só `x-sura-consumidor` de `issueFileReadUrl`).

**Metas de desempenho**: `getMyProfile` com foto ganha uma chamada a `issueFileReadUrl`, com timeout, retentativa e circuit breaker, como o cliente de Arquivos que já existe (HLD geral, seção 5.4); sem foto, nenhuma chamada nova. SC-002: autocadastro em até 3 minutos.

**Restrições**: LGPD — o CPF recusado não é gravado, logado nem auditado em texto claro (ADR-057, item 4; constituição, IV). O limite é *fail closed*.

**Escala e escopo**: 1 tela com 4 etapas e 22 frames; 3 operações do contrato; volume baixo (só usuários em `registration_pending`).

## Verificação da constituição

| Princípio | Situação | Como |
| --- | --- | --- |
| I. Spec primeiro | Passa | `spec.md` e este plano antes do código, na mesma branch. Ajustes ao `spec.md` vão à PO (lista no relatório). |
| II. Contrato primeiro | Passa | Contratos de Usuários e de Arquivos alterados nesta branch, antes do código, só com acréscimos ([contracts/](contracts/README.md)); `camelCase`, `/api/v1`, ADR-011 e ADR-019. Nenhuma rota ou campo removido. |
| III. Dados por serviço | Passa | Contador no banco do `users-api`. `photoStatus` não é replicado: é consultado no Arquivos a cada resposta (ADR-015). |
| IV. Segurança e LGPD | Passa, com ADR pendente de merge | O limite é a decisão de mão única do ADR-057 (PR #205, sem merge): o código do limite espera o merge. O consumidor novo de `issueFileReadUrl` usa o token de serviço (ADR-031) e só pede a foto do próprio usuário autenticado. Mensagem de permissão sem nome técnico (FR-009). |
| V. Auditoria | Passa | Dois eventos novos sem CPF (ADR-008); logs JSON com correlação (`sura-common`). |
| VI. Testes em camadas | Passa | Unitários (janela do limite, mapeamento da situação da foto, `details.fields`), de contrato (429, 400 com `fields`, `photoStatus`) e de integração (contador no Postgres). Cada cenário de aceite tem teste no `tasks.md`. |
| VII. Telas e estados | Passa, com 2 pontos de UX/UI em aberto | Frames USR 17.01 a 17.22 no `spec.md`. Dois pontos sem frame ou sem requisito: [UX-1 e UX-2](#pontos-que-dependem-da-uxui). |
| VIII. Cliente sem regra | Passa | O app só traduz respostas; o limite vale no servidor. |
| IX. Simplicidade | Passa | Sem serviço, tabela ou dependência nova; sem mensageria para a foto. |

Conferida de novo depois do desenho: sem violação. "Acompanhamento de complexidade" vazio.

## Contratos e decisões do acervo

- **Contratos**:
  - [Contrato OpenAPI de Usuários](../../docs/04-contratos/openapi/usuarios.openapi.yaml): `getMyProfile`, `updateMyProfile` e `completeMyRegistration` (para `AJUSTE_APROVADO`), `User.photoStatus`, `ProfilePhotoStatus`, `details.fields` na resposta `ValidationError` e a resposta `CpfAttemptsExceeded`. Cabeçalho do arquivo intocado (C11).
  - [Contrato OpenAPI de Arquivos](../../docs/04-contratos/openapi/arquivos.openapi.yaml): `usuarios` em `x-sura-consumidor` de `issueFileReadUrl`.
  - Detalhe em [contracts/README.md](contracts/README.md).
- **ADRs**: ADR-001, ADR-007 (só autenticação), ADR-008, ADR-011, ADR-012, ADR-015, ADR-019, ADR-021, ADR-023, ADR-026, ADR-027, ADR-031 e **ADR-057 — CPF já em uso no autocadastro e limite de tentativas** (PR #205, **sem merge**; as tarefas do limite esperam o merge). O ADR-055 (mesmo PR) muda `User` para a SPEC-015 e não conflita com `photoStatus`, que só vem no próprio perfil.
- **Decisões do Suricato**: `DEC-074` (q1 a q4), `DEC-062` q1.

## Decisões do plano

Todas de mão dupla pelo teste do AGENTS.md (acréscimos opcionais, sem dado salvo alterado, desfazer em menos de 1 dia). A de mão única desta spec (limite de tentativas) já está no ADR-057.

### D1 — Situação da foto pela resposta do próprio perfil (T10)

**Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10):** campo opcional `photoStatus` (`verifying`, `approved`, `rejected`, schema `ProfilePhotoStatus`) em `User`, só nas respostas do próprio perfil e só com `photoFileId`. O `users-api` o obtém de `issueFileReadUrl` (200, 409 e 404), a cada resposta, com o token de serviço do `users-api` em `Authorization` e o do usuário em `X-Forwarded-Authorization`, como o cliente do Chat (`services/chat-api/src/chat_api/infrastructure/clients/files_api_read_url.py`) e o `service_token.py` que o `users-api` já tem; Arquivos indisponível omite o campo. O contrato de Arquivos ganha `usuarios` como consumidor.
**Motivo:** o app não tem como consultar a foto sem `files.files.read`; a situação muda de forma assíncrona, e o Arquivos não avisa (pesquisa, R1). O nome provisório `photoStatus` fica, coerente com `status`.
**Como desfazer:** retirar o campo, o schema e o consumidor dos contratos e a chamada do `users-api`; o app volta a não mostrar o USR 17.21. Nada gravado.

### D2 — Foto já recusada no envio (USR 17.16)

**Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10):** o app não consulta a situação durante o fluxo. `completeMyRegistration` recusa a foto já reprovada com `VALIDATION_ERROR` em `photoFileId` (comportamento atual, agora descrito no contrato), e o app leva à etapa Perfil no estado do USR 17.16.
**Motivo:** único ponto em que o servidor conhece a situação sem rota nova (pesquisa, R2).
**Como desfazer:** voltar a tratar `photoFileId` como falha genérica no app.

### D3 — `details.fields` (T11)

**Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10):** lista sem repetição de todos os caminhos recusados, na ordem do corpo, só em `completeMyRegistration`; `details.field` = primeiro da lista; `details.reason` vale para ele. O app marca todos os campos e vai à etapa do primeiro.
**Motivo:** FR-002 e USR 17.06 (pesquisa, R3).
**Como desfazer:** o servidor deixa de mandar `fields`; o app já cai em `field` quando a lista não vem.

### D4 — Código, ordem e armazenamento do limite (ADR-057)

**Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10):** `USER_CPF_ATTEMPTS_EXCEEDED`, HTTP 429, `Retry-After` em segundos; ordem corpo → situação → limite → CPF → foto; janela fixa a partir da primeira recusa contada; colunas `cpf_refusals_count` e `cpf_refusals_window_started_at` em `users`; gravação da recusa em transação própria, inclusive na corrida de `IntegrityError`; falha do contador = 503 `SERVICE_UNAVAILABLE`; auditoria `UserRegistrationCpfRefused` e `UserRegistrationAttemptsExceeded` sem CPF. No app, só esse código mostra o aviso do USR 17.22; outro 429 (gateway) cai na falha genérica do USR 17.19.
**Motivo:** o ADR-057 deixa o nome e o detalhe ao plano; o ADR-019 aceita código novo quando o cliente o trata de outro jeito (pesquisa, R4).
**Como desfazer:** o do ADR-057 (retirar o contador e a resposta 429); a migração tem `downgrade`.

### D5 — `updateMyProfile` vincula a foto nova

**Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10):** `updateMyProfile` chama `linkFile` para um `photoFileId` novo antes de confirmar, com as mesmas recusas de `completeMyRegistration` (400 em `photoFileId`, 503). Usada por "Enviar nova foto" do USR 17.21.
**Motivo:** o contrato de Arquivos manda o consumidor vincular o arquivo ao salvar o `fileId`; sem o vínculo, a rotina de órfãos removeria a foto nova em 24 horas (pesquisa, R6). Correção de conformidade.
**Como desfazer:** retirar a chamada; o contrato volta a não citar o vínculo.

### D6 — Marca de aviso visto no aparelho (FR-010)

**Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10):** a verificação roda depois do `getMyProfile` da abertura (`access-stage.js`) e quando o app volta ao primeiro plano (`AppState` → `active`), só com o acesso liberado; a marca é por usuário e `photoFileId`, num arquivo do app (`expo-file-system`; no web, `localStorage`), apagada na saída da conta.
**Motivo:** FR-010 (pesquisa, R5).
**Como desfazer:** apagar a marca e a verificação; nada no servidor.

### D7 — "Não encontrado" e "indisponível" na consulta de CEP (USR 17.09 e 17.10)

**Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10):** o contrato de `lookupAddressByPostalCode` não muda: CEP inexistente e ViaCEP sem resposta voltam como 404 `ADDRESS_NOT_FOUND` e mostram o texto do USR 17.09; o texto do USR 17.10 aparece quando o próprio Serviço de Usuários não responde (rede, 5xx, tempo esgotado do app).
**Motivo:** o contrato já junta os dois casos do ViaCEP de propósito (ADR-027), e separá-los mudaria uma operação que o mapa G2 não dá a esta spec; nos dois textos a pessoa preenche à mão e segue.
**Como desfazer:** acrescentar ao 404 um código ou `details` que separe o ViaCEP indisponível, numa spec própria, e trocar o mapeamento no app.

### Fora desta spec

- A notificação da foto recusada (FR-010, "quando elas existirem") é da SPEC-028; nenhuma tarefa aqui.

## Comportamento do app por resposta de `completeMyRegistration`

| Resposta | Tela |
| --- | --- |
| 200 | USR 17.20 |
| 400 `VALIDATION_ERROR` com `fields` (ou só `field`) | Marca cada campo com a mensagem do frame; vai à etapa do primeiro; aviso "A conta não foi criada" no topo quando há campos em mais de uma etapa (USR 17.06) |
| 400 em `photoFileId` | Etapa Perfil, estado recusado (USR 17.16) |
| 409 `USER_CPF_ALREADY_IN_USE` | Etapa Dados, "Este CPF já tem uma conta na rede.", sem link (USR 17.05) |
| 409 `USER_INVALID_STATE` | Já concluído: segue para o início (comportamento atual) |
| 429 `USER_CPF_ATTEMPTS_EXCEEDED` | Etapa Dados, aviso "Muitas tentativas com CPF já cadastrado" / "Tente de novo amanhã ou fale com o RH." (USR 17.22, FR-015) |
| Outro 429, 503, rede | Revisão, alerta "Não foi possível criar sua conta", dados mantidos, "Tentar novamente" (USR 17.19) |

## Pontos que dependem da UX/UI

Não decididos aqui; rascunhos de DEC no relatório do planejamento. As tarefas que dependem deles estão marcadas no `tasks.md`.

- **UX-1** — [NEEDS CLARIFICATION (DEC-084 q1, https://suricatotask.lovable.app/decisoes): o que a tela mostra depois de "Enviar nova foto" no pop-up do USR 17.21 — envio em andamento, sucesso e falha não têm frame.] O resto do aviso (abrir o pop-up, "Agora não", abrir a escolha de foto e gravar a foto por `updateMyProfile`) não depende deste ponto.
- **UX-2** — [NEEDS CLARIFICATION (DEC-084 q2, https://suricatotask.lovable.app/decisoes): destino do botão "Cancelar" da barra de ação da etapa Dados (USR 17.01 a 17.06 e 17.22), que não tem requisito na spec; o código atual encerra a sessão e volta ao login pelo "Voltar".] Até a resposta, o código mantém o comportamento atual.

O frame USR 17.22 já existe e tem o texto do FR-015 (conferido em 2026-12-10); o pedido da Mensagem 4 à UX/UI está atendido.

## Estrutura do projeto

### Documentação (desta funcionalidade)

```text
specs/017-autocadastro/
├── spec.md
├── plan.md              # este arquivo
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/README.md  # resumo; o oficial está em docs/04-contratos/
└── tasks.md
```

### Código-fonte (raiz do repositório)

```text
services/users-api/
├── alembic/versions/            # migração: colunas do contador (D4)
├── src/users_api/
│   ├── api/self_registration.py # 429, details.fields, photoStatus no presenter
│   ├── application/
│   │   ├── self_registration_service.py  # limite, auditoria, foto no update
│   │   ├── ports/self_registration.py    # contador e situação da foto
│   │   └── errors.py                     # CpfAttemptsExceededError
│   ├── domain/
│   │   ├── audit.py                      # ações novas
│   │   └── cpf_refusal_window.py         # janela do limite (puro)
│   └── infrastructure/
│       ├── postgres_self_profile_repository.py
│       ├── database/models/              # colunas novas
│       └── clients/files_api_profile_photo_status.py  # issueFileReadUrl
└── tests/{unit,contract,integration}/

apps/mobile/src/
├── app/first-access/registration.jsx
├── features/first-access/
│   ├── registration-form-model.js
│   ├── components/Registration*Step, RegistrationReview, RegistrationDone
│   ├── components/RejectedPhotoNotice/   # pop-up do USR 17.21
│   ├── rejected-photo-notice.js          # regra "uma vez por foto"
│   └── __tests__/
├── providers/AuthProvider.jsx            # verificação ao abrir e ao voltar
└── services/users/users-service.{api,mock}.js
```

**Decisão de estrutura**: segue as camadas do `users-api` e as pastas do app já usadas pela TASK-USER-021 e pela TASK-USER-022, sem pasta nova além do componente do pop-up e do módulo da marca.

## Acompanhamento de complexidade

Sem violações.
