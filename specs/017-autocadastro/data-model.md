# Modelo de dados: Autocadastro no primeiro acesso (SPEC-017)

Só o que muda. O usuário, o autocadastro e o endereço seguem a [FEAT-USER-013](../../docs/03-modulos/usuarios/features/feat-user-013-autocadastro-no-primeiro-acesso.md) e o [Contrato OpenAPI de Usuários](../../docs/04-contratos/openapi/usuarios.openapi.yaml) (`User`, `RegistrationInput`, `Address`).

## 1. Banco do `users-api` (ADR-001)

### Tabela `users` — colunas novas (ADR-057, item 3)

| Coluna | Tipo | Nulo | Padrão | Uso |
| --- | --- | --- | --- | --- |
| `cpf_refusals_count` | `integer` | não | `0` | Recusas por `USER_CPF_ALREADY_IN_USE` na janela atual |
| `cpf_refusals_window_started_at` | `timestamptz` | sim | — | Horário da primeira recusa contada na janela atual |

Migração Alembic aditiva, sem preencher dados (as colunas nascem vazias), reversível pelo `downgrade`. Nenhum CPF recusado é guardado.

### Regras da janela

- **Bloqueado** quando `cpf_refusals_count >= 5` e `agora < cpf_refusals_window_started_at + 24 h`. `Retry-After` = segundos até `cpf_refusals_window_started_at + 24 h`, arredondado para cima.
- **Registrar recusa:** se a janela está vazia ou vencida (`agora >= início + 24 h`), `início = agora` e `count = 1`; senão, `count += 1`.
- A gravação da recusa é confirmada numa transação própria, mesmo que o autocadastro seja recusado.
- A conclusão do autocadastro (`active`) não zera as colunas: elas deixam de ser lidas, porque a operação só existe em `registration_pending`.

### Transições

```text
registration_pending ──(dados válidos, CPF livre, sem bloqueio)──▶ active
registration_pending ──(CPF em uso)──▶ registration_pending  [+1 recusa; 409]
registration_pending ──(5 recusas na janela)──▶ registration_pending  [429 até início + 24 h]
```

### Auditoria (ADR-008)

| Ação | Quando | Metadados |
| --- | --- | --- |
| `UserRegistrationCpfRefused` | Cada 409 por CPF em uso, inclusive na corrida de `IntegrityError` | `refusalsInWindow` (número) — sem CPF |
| `UserRegistrationAttemptsExceeded` | Cada 429 pelo limite | `retryAfterSeconds` — sem CPF |

## 2. Situação da foto de perfil (`photoStatus`)

Calculada a cada resposta do próprio perfil, sem gravação (R1 da [pesquisa](research.md)).

| Resposta de `issueFileReadUrl` | `photoStatus` |
| --- | --- |
| 200 | `approved` |
| 409 `FILE_IN_QUARANTINE` | `verifying` |
| 404 `FILE_NOT_FOUND` | `rejected` |
| 5xx, rede, circuito aberto ou 400 | campo omitido |
| sem `photoFileId` | campo omitido |

## 3. Aplicativo (`apps/mobile`)

### Estado do formulário

Sem mudança no `EMPTY_REGISTRATION`. Novos sinais de interface na tela de autocadastro:

- `cpfAttemptsExceeded` (booleano): mostra o aviso do USR 17.22 na etapa Dados; o "Continuar" e o "Criar conta" seguem disponíveis, e um novo envio repete a recusa enquanto o servidor a mantiver.
- `PHOTO_STATE.REJECTED` passa a ser atingido também pela recusa de `photoFileId` no envio (R2).

### Marca de aviso visto (FR-010)

| Chave | Valor | Onde | Apagada quando |
| --- | --- | --- | --- |
| `userId` + `photoFileId` recusado | visto (sem conteúdo pessoal) | arquivo do app (`expo-file-system`); no web, `localStorage` | saída da conta ou outro `photoFileId` |
