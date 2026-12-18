# Guia de validação: Autocadastro no primeiro acesso (SPEC-017)

Como provar que a entrega funciona. O detalhe do contrato está em [`contracts/`](contracts/README.md), e o do banco, em [`data-model.md`](data-model.md).

## Pré-requisitos

- Ambiente local do [ADR-022](../../docs/02-arquitetura/adrs/ADR-022-ambiente-de-desenvolvimento-local.md): `users-api`, `files-api`, `auth-api` e `org-api` rodando, com o Docker Compose de `infra/`.
- Migração do `users-api` aplicada (`alembic upgrade head` em `services/users-api`).
- Um convite enviado e a senha temporária trocada: o usuário fica em `registration_pending` (ADR-026).
- Para o app sem backend: `EXPO_PUBLIC_USE_MOCKS=true` (mock de cliente, [`apps/mobile/docs/mocks.md`](../../apps/mobile/docs/mocks.md)).

## Verificações automatizadas

```bash
python -m ruff check services/users-api/src services/users-api/tests
python -m pytest services/users-api
npm --prefix apps/mobile test
npm --prefix apps/mobile run lint
cd apps/mobile && npx tsc --noEmit
npx --yes @redocly/cli@latest lint docs/04-contratos/openapi/usuarios.openapi.yaml
npx --yes @redocly/cli@latest lint docs/04-contratos/openapi/arquivos.openapi.yaml
```

## Cenários de ponta a ponta (manual, no app)

| # | Passos | Resultado esperado |
| --- | --- | --- |
| 1 | Percorrer Dados, Endereço, Perfil (pular) e Revisão com dados válidos; "Criar conta" | USR 17.20; "Ir para o início" leva à home |
| 2 | Enviar com um CPF já usado | Etapa Dados, "Este CPF já tem uma conta na rede.", sem "Já tenho conta — Entrar" (USR 17.05) |
| 3 | Repetir o passo 2 até a 6ª tentativa, depois trocar o CPF por um livre | Da 6ª em diante, aviso do USR 17.22 na etapa Dados, mesmo com CPF livre; resposta 429 `USER_CPF_ATTEMPTS_EXCEEDED` com `Retry-After` |
| 4 | Ajustar a janela do usuário para 24 h atrás (`UPDATE users SET cpf_refusals_window_started_at = now() - interval '24 hours' WHERE id = '<id do usuário>';`, no banco do `users-api`) e enviar com CPF livre | Conta criada |
| 5 | CEP com 7 números | "Confira o CEP: são 8 números.", sem consulta (USR 17.11) |
| 6 | Subir o Compose de `infra/compose/` com `FILES_SCAN_SIMULATED_RESULT=reject` (vale para o `files-api` e o `files-quarantine`), escolher uma foto, esperar a passagem da rotina de quarentena (`FILES_QUARANTINE_INTERVAL_SECONDS`, 30 s por padrão) e tocar em "Criar conta" | Etapa Perfil com "Escolher outra foto" e "Continuar sem foto" (USR 17.16); concluir sem foto |
| 7 | Subir o Compose com `FILES_SCAN_SIMULATED_RESULT=no_response` e concluir com a foto em verificação; esperar mais de 15 minutos, quando a rotina de quarentena remove a foto sem resultado (ADR-023); fechar e abrir o app | Pop-up do USR 17.21 uma vez; "Agora não" fecha e ele não volta para a mesma foto |
| 8 | Desligar a rede na Revisão e tocar em "Criar conta" | Alerta do USR 17.19, dados mantidos, "Tentar novamente" |

## Conferência com o Figma

Cada tela contra os frames USR 17.01 a 17.24 da página SPEC 017 — AUTOCADASTRO, pelo MCP do Figma; resultado tela por tela na descrição do PR.
