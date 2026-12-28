# Contratos da SPEC-017

Esta pasta não substitui o contrato oficial (constituição, princípio II). As mudanças estão nos arquivos de `docs/04-contratos/openapi/`, nesta branch; aqui fica só o resumo, para a revisão.

## [Contrato OpenAPI de Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml)

Só acréscimos e só nas operações do próprio perfil (C11 do mapa G2). O cabeçalho do arquivo (`# Controle do documento`, `info`, `x-sura-adrs`) não foi alterado: o último PR a receber merge entre as specs que mexem neste arquivo o resolve.

| Onde | Mudança | Origem |
| --- | --- | --- |
| `getMyProfile` | `x-sura-status` → `AJUSTE_APROVADO`; descreve `photoStatus` | T10 |
| `updateMyProfile` | `x-sura-status` → `AJUSTE_APROVADO`; `photoFileId` novo é vinculado por `linkFile`; resposta 503; `photoStatus` | R6 da pesquisa |
| `completeMyRegistration` | `x-sura-status` → `AJUSTE_APROVADO`; sai a `x-sura-pendencia` da P-03 (`DEC-074` q3); limite do ADR-057; ordem das verificações; `details.fields`; foto recusada como `VALIDATION_ERROR` em `photoFileId`; respostas 429 e 503 | T11, T12, ADR-057 |
| `User.photoStatus` | Campo novo, opcional, só de leitura | T10 |
| `ProfilePhotoStatus` | Schema novo: `verifying`, `approved`, `rejected` | T10 |
| Resposta `ValidationError` | Descrição ganha `details.fields`, opcional; `details.field` mantido | T11 |
| Resposta `CpfAttemptsExceeded` | Nova: 429 `USER_CPF_ATTEMPTS_EXCEEDED`, com `Retry-After` | ADR-057 |

## [Contrato OpenAPI de Arquivos](../../../docs/04-contratos/openapi/arquivos.openapi.yaml)

| Onde | Mudança |
| --- | --- |
| `issueFileReadUrl` | `usuarios` entra em `x-sura-consumidor`, e a descrição diz para que o Serviço de Usuários a usa (R1 da pesquisa) |

Validação: `npx --yes @redocly/cli@latest lint` nos dois arquivos, sem erros nem avisos (2026-12-10).

## Mock de cliente (ADR-021)

O mock de cliente do app (`apps/mobile/src/services/users/users-service.mock.js`) passa a reproduzir `photoStatus`, `details.fields`, `USER_CPF_ATTEMPTS_EXCEEDED` (com o contador de 5 recusas) e a recusa de `photoFileId`.
