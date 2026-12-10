# Pesquisa: Autocadastro no primeiro acesso (SPEC-017)

Fase 0 do `/speckit-plan`. Cada item traz a decisão, o motivo e as alternativas. As decisões marcadas "Tech Lead, aceita de antemão no modo direto, 2026-12-10" estão registradas também no [`plan.md`](plan.md), com "Como desfazer".

Fontes: [`spec.md`](spec.md) (passada da PO de 2026-12-10, commit `eff4c9f5`); respostas do Tech Lead de 2026-12-09 ao mapa de contrato e brechas do G2 (T10, T11, T12 e C11); [ADR-057 — CPF já em uso no autocadastro e limite de tentativas](../../docs/02-arquitetura/adrs/ADR-057-cpf-ja-em-uso-e-limite-de-tentativas.md) (PR #205, **sem merge**); `DEC-074` e `DEC-062` q1 (aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes)); código da `dev` em `services/users-api`, `services/files-api` e `apps/mobile`; frames USR 17.21 e 17.22 conferidos pelo MCP do Figma em 2026-12-10.

## R1 — De onde vem a situação da foto de perfil (T10)

- **Decisão:** a resposta do próprio perfil ganha o campo opcional `photoStatus` (schema `ProfilePhotoStatus`, valores `verifying`, `approved` e `rejected`). O `users-api` o calcula a cada resposta do próprio perfil (`getMyProfile`, `completeMyRegistration` e `updateMyProfile`) quando há `photoFileId`, chamando `issueFileReadUrl` do Serviço de Arquivos com o token de serviço (ADR-031): 200 → `approved`; 409 `FILE_IN_QUARANTINE` → `verifying`; 404 `FILE_NOT_FOUND` → `rejected`. A URL devolvida é descartada. Com o Serviço de Arquivos indisponível ou o circuito aberto, o campo é omitido e o perfil sai normalmente (ADR-015, "o recurso é devolvido sem a foto").
- **Motivo:** o app não consegue saber sozinho: `getFile` e `getFilePreviewUrl` exigem `files.files.read` sem escopo, que o convidado pode não ter (cópia dos perfis do cargo, ADR-030). O `users-api` é o dono do `photoFileId` e já integra com Arquivos. `issueFileReadUrl` é a operação interna que o Chat já usa para a foto de perfil a partir do `photoFileId` de Usuários (SPEC-022); `404` cobre a reprovação e a falta de resultado em 15 minutos, que para a pessoa é a mesma coisa (ADR-023, *fail closed*). O nome `photoStatus` segue `status` do próprio `User`; os valores seguem o `snake_case` dos enums do contrato.
- **Consequência no contrato de Arquivos:** `issueFileReadUrl` passa a listar `usuarios` em `x-sura-consumidor` (acréscimo de consumidor, sem mudar rota nem campo), na mesma branch.
- **Alternativas:** (a) o app consultar `getFile` — depende de `files.files.read`; (b) Arquivos avisar Usuários da reprovação por evento — cria mensageria que não existe (constituição, IX); (c) guardar a situação no banco de Usuários — replicação sem gatilho, porque a reprovação é assíncrona e o Arquivos não avisa (princípio III).

## R2 — Foto recusada antes da conclusão (USR 17.16)

- **Decisão:** durante o fluxo, o app não consulta a situação da foto. Depois do envio, mostra "Foto em verificação" (USR 17.15) e deixa continuar. Se a foto já tiver sido reprovada quando a pessoa toca em "Criar conta", `linkFile` responde 404, e `completeMyRegistration` recusa com `VALIDATION_ERROR` e `details.field: photoFileId` (comportamento atual do `users-api`). O app leva a pessoa à etapa Perfil no estado do USR 17.16 ("Escolher outra foto" e "Continuar sem foto").
- **Motivo:** é o único momento em que o servidor sabe a situação antes de existir o perfil ativo, sem rota nova; o resultado é o "quando o resultado chega" do cenário 5 da história 4.
- **Alternativas:** consultar a situação a cada poucos segundos na etapa Perfil — exigiria rota nova ou `files.files.read`.

## R3 — Erro de validação com vários campos (T11)

- **Decisão:** em `completeMyRegistration`, o `VALIDATION_ERROR` traz, além de `details.field` (o primeiro campo recusado, mantido), `details.fields`: a lista, sem repetição, de todos os caminhos recusados (`firstName`, `address.postalCode`, `photoFileId`…), na ordem do corpo. `details.reason` continua valendo só para `details.field`. O acréscimo é opcional e vai na descrição da resposta compartilhada `ValidationError`, que já aceita `details` livre (`additionalProperties: true`); as demais operações não mudam.
- **Motivo:** o USR 17.06 mostra campos de mais de uma etapa e manda à primeira etapa com campo indicado (FR-002); hoje o servidor devolve só o primeiro erro do Pydantic.
- **Alternativas:** schema de erro próprio para o autocadastro — duplicaria o envelope do ADR-011.

## R4 — Limite de recusas por CPF em uso (T12, ADR-057)

- **Decisão:**
  - Código `USER_CPF_ATTEMPTS_EXCEEDED`, HTTP 429, com o cabeçalho `Retry-After` (segundos até completar 24 horas da primeira recusa contada), na resposta própria `CpfAttemptsExceeded`. O ADR-057 deixa o nome ao plano; o ADR-019 permite código novo quando o cliente o trata de forma diferente — aqui, a mensagem do USR 17.22 na etapa Dados, distinta do 429 do gateway, que segue como falha genérica (USR 17.19). O nome segue `PASSWORD_CODE_ATTEMPTS_EXCEEDED`.
  - Ordem das verificações: corpo (400) → situação (`USER_INVALID_STATE`) → limite (429) → CPF em uso (409) → vínculo da foto. O limite vem antes de consultar o CPF (ADR-057, item 2).
  - Janela fixa: começa na primeira recusa contada; com 5 recusas, recusa até `início + 24 h`; passada a janela, a próxima recusa abre outra.
  - Contador em duas colunas da tabela `users` do `users-api` (ADR-057, item 3), gravado numa transação própria, que confirma mesmo quando o autocadastro é recusado. A corrida de CPF (`IntegrityError`) também conta.
  - Falha ao ler ou gravar o contador recusa a operação com 503 `SERVICE_UNAVAILABLE` (*fail closed*). O contador fica no mesmo banco do usuário: se ele cair, a operação toda já falha; `AUTH_RATE_LIMIT_UNAVAILABLE` fica restrito ao limitador da Auth API (ADR-019).
  - Auditoria (ADR-008): `UserRegistrationCpfRefused` e `UserRegistrationAttemptsExceeded`, com usuário, horário e correlação, sem CPF.
- **Motivo:** ADR-057, itens 1 a 4.
- **Alternativas:** Redis do ADR-009 (descartado pelo ADR-057); janela deslizante (mais estado, sem ganho para 5 tentativas).

## R5 — Aviso de foto recusada depois da conclusão (FR-010)

- **Decisão:** o app lê `photoStatus` do `getMyProfile` que já faz ao abrir (`access-stage.js`) e de novo quando volta ao primeiro plano (`AppState` → `active`). Com `rejected` e sem marca de aviso visto para aquele `photoFileId`, mostra o pop-up do USR 17.21 (componente `AppModal`) uma vez. A marca é guardada no aparelho por usuário e `photoFileId`, num arquivo do app (`expo-file-system`, como o `install-marker.js`); é apagada na saída da conta. Não é dado pessoal sensível (só o identificador do arquivo).
- **Motivo:** FR-010 ("a situação da foto vem do servidor, e o aplicativo só guarda que o aviso já foi visto").
- **Alternativas:** guardar a marca no servidor — campo novo de escrita, sem pedido da spec.

## R6 — "Enviar nova foto" no pop-up

- **Decisão:** "Enviar nova foto" abre a escolha de foto (o mesmo `ImagePicker` do autocadastro, com as regras do ADR-015), envia a foto ao Serviço de Arquivos e grava o novo `photoFileId` por `updateMyProfile`. O `updateMyProfile` passa a chamar `linkFile` antes de confirmar, como o autocadastro, porque o contrato de Arquivos manda o consumidor vincular o arquivo ao salvar o `fileId`; sem isso, a rotina de órfãos removeria a foto nova em 24 horas e ela apareceria como recusada. É correção de conformidade, sem mudança de contrato.
- **Lacuna de tela (pedido à UX/UI):** nenhum frame mostra o envio, o sucesso e a falha da nova foto a partir do pop-up. Rascunho de DEC no relatório do planejamento; até a resposta, o código usa o comportamento provisório descrito no `plan.md` e a conferência fica esperando o frame.

## R7 — Textos e decisões já tomadas aplicadas ao código atual

- O código da TASK-USER-022 ainda mostra "Já tenho conta — Entrar" e a mensagem de CEP antiga ("CEP inválido. Confira os números digitados."). Saem pela `DEC-074` q1 e pela `DEC-062` q1 ("Confira o CEP: são 8 números.").
- O campo "E-mail de acesso" não existe no código da etapa Dados (`DEC-074` q2); a Revisão segue mostrando o e-mail do convite.
- Sem rascunho (`DEC-074` q4, FR-015 da SPEC-014), sem aceite de termos nem dado obrigatório extra (`DEC-074` q3): sai a `x-sura-pendencia` de `completeMyRegistration` sobre a P-03.
- O frame USR 17.22 existe (conferido em 2026-12-10) e traz "Muitas tentativas com CPF já cadastrado" e "Tente de novo amanhã ou fale com o RH.", como o FR-015.
