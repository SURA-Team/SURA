# Modelo de dados: Edição e reativação de usuário

**Spec**: [spec.md](spec.md) | **Pesquisa**: [research.md](research.md)

Uma tabela nova no `users-api`, para a reativação pendente e concluída; nenhuma coluna nova na Auth API. Os formatos públicos ficam no [Contrato OpenAPI de Usuários](../../docs/04-contratos/openapi/usuarios.openapi.yaml) (`reactivateUser`) e no [Contrato OpenAPI de Autenticação e Acessos](../../docs/04-contratos/openapi/autenticacao-e-acessos.openapi.yaml) (`issueTemporaryPassword`).

## 1. `users-api`

### `user_reactivations` (tabela nova, migração Alembic)

Registro da reativação e da repetição segura (research D2 e D4). Uma linha por pedido aceito.

| Coluna | Tipo | Regra |
| --- | --- | --- |
| `id` | texto(36), PK | `reactivationId`; é a `Idempotency-Key` enviada à Auth API |
| `user_id` | texto(64), FK `users.id`, índice | Usuário reativado |
| `idempotency_key` | texto(255) | Chave recebida do cliente. Única com `user_id` |
| `property_id`, `sector_id`, `job_title_id` | texto(64) | Vínculo pedido; os ids pertencem a Estrutura Organizacional |
| `requested_by` | texto(64), nulo | Quem pediu, da claim `sub`; sem FK, como `invited_by` |
| `requested_at` | data e hora | Criação da pendente |
| `confirmed_at` | data e hora, nulo | Preenchido na confirmação; nulo = pendente |
| `superseded_at` | data e hora, nulo | Preenchido quando outra chave substitui a pendente (research D2) |
| `previous_status`, `new_status` | texto(32) | `inactive` e a situação de volta: `active` ou, sem o autocadastro concluído, `registration_pending` (ADR-056, item 2). É o "antes e depois" do histórico (`RN-ORG-148`) |

- **Pendente**: `confirmed_at` e `superseded_at` nulos. No máximo uma por usuário: a criação de outra marca a anterior como substituída, na mesma transação, com trava consultiva por usuário (`pg_advisory_xact_lock`, como o convite faz por e-mail).
- **Pendente vencida**: `requested_at` há mais de 24 horas é tratada como substituída na criação seguinte (research D2).
- **Concluída**: é o histórico funcional da reativação (ADR-029). A substituída não aparece como reativação.

### Transições do usuário

| Momento | `users.status` | `user_official_links` | `user_official_link_history` | `user_roles` |
| --- | --- | --- | --- | --- |
| Pendente criada | `inactive` (sem mudança) | Vínculo antigo, escondido na leitura | Sem mudança | Sem mudança |
| Auth API confirmou | `inactive` | Sem mudança | Sem mudança | Sem mudança |
| Confirmação (uma transação) | `active` ou `registration_pending` (`new_status`) | Vínculo novo | Recebe o vínculo antigo, com `ended_at` da última inativação e `ended_by` nulo | Cópia dos perfis do novo cargo; o `admin` sai |

**Situação de volta**: `status_after_reactivation` (`domain/reactivation.py`). O autocadastro está concluído quando o usuário tem nome (`first_name` e `last_name`), que só `completeMyRegistration` grava e nada apaga. É o critério que o serviço já usa para omitir o `name`; o `registered_at` não serve, porque a carga local cria usuários ativos sem ele. Sem coluna nova.

### Objetos de domínio (novos)

| Objeto | Onde | Conteúdo |
| --- | --- | --- |
| `ReactivationRequest` | `domain/reactivation.py` | `user_id`, `idempotency_key`, `OfficialLinkIds` |
| `PendingReactivation` | `domain/reactivation.py` | `reactivation_id`, `user_id`, vínculo, `resumed` (retomada da mesma chave) |
| `ReactivatedUser` | `domain/reactivation.py` | `user_id`, situação de volta, nome, vínculo com os nomes (`OfficialLinkNames`), `reactivated_at` |
| `REACTIVATABLE_STATUSES` | `domain/reactivation.py` | Só `inactive` |

Erros novos em `application/errors.py`: `IdempotencyKeyReusedError` (409 `IDEMPOTENCY_KEY_REUSED`) e `ReactivationSupersededError` (503 na confirmação, research D2). `UserInvalidStateError`, `JobTitleWithoutRolesError`, `UserNotFoundError`, `InvalidFieldError` e `TemporaryPasswordUnavailableError` já existem.

### Auditoria (`domain/audit.py`)

| Ação | Quando | Metadados (nunca CPF, endereço, e-mail ou senha) |
| --- | --- | --- |
| `UserReactivationRequested` | Pendente criada, não na retomada | `reactivationId`, `propertyId`, `sectorId`, `jobTitleId` |
| `UserReactivated` | Confirmação | `reactivationId`, `previousStatus`, `newStatus`, ids do vínculo, `roles` (códigos) |
| `UserReactivated` (`success: false`) | Auth API indisponível | `reactivationId`, `failure` (tipo do erro) |

## 2. Auth API

Sem tabela nem coluna nova (research D5).

| Estado | Onde fica hoje | Efeito da reativação |
| --- | --- | --- |
| Senha definitiva | `users.password_hash` (credencial) | Apagada (nula) na emissão com `purpose: reactivation` |
| Senha temporária vigente (indicador de troca obrigatória) | `temporary_passwords`, a não invalidada | A anterior é invalidada; a nova vale 24 horas |
| Sessões e refresh tokens | `sessions`, `refresh_tokens` | Revogados (`revoke_user`) |
| Cache de autorização | Redis (ADR-009) | Invalidado para o usuário |

| Operação | Muda o indicador |
| --- | --- |
| `issueTemporaryPassword` (qualquer finalidade) | Liga |
| `changePassword` com a temporária | Desliga (já hoje) |
| `resetPassword` | Desliga (novo) |

A situação do Serviço de Usuários passa a ser guardada também crua no usuário de autenticação (`directory_status`), para `forgotPassword` distinguir o convidado sem senha definitiva (`invited`), que não redefine, do reativado sem senha definitiva (`active` ou `registration_pending`), que redefine. O `invited` com senha definitiva redefine; o `invitation_expired` não permite sessão e não redefine (research D5).

## 3. Estado de tela do aplicativo

### Formulário (`features/users/user-reactivation.js`)

| Campo ou estado | Conteúdo |
| --- | --- |
| `propertyId`, `sectorId`, `jobTitleId` | Escolhidos nas opções de `getReactivationOptions`; trocar a propriedade limpa setor e cargo, como no convite |
| `idempotencyKey` | Gerada na confirmação; descartada a cada edição (research D10) |
| `isDirty` | Algum campo preenchido: sair pede o USR 16.14 |
| `outcome` | Um dos resultados da tabela do research D11 |

### Botão no aviso do convite (research D9)

| Condição | Botão "Reativar usuário" |
| --- | --- |
| Sem `users.users.reactivate`, ou sem `users.users.read` sem escopo | Não aparece |
| Com as duas, busca em andamento ou com falha | Não aparece |
| Com as duas, item com `email` igual ao digitado | Aparece e abre `/users/<id>` |
| Com as duas, nenhum item igual | Não aparece |
