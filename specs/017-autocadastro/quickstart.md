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
| 4 | Ajustar `cpf_refusals_window_started_at` do usuário para 24 h atrás e enviar com CPF livre | Conta criada |
| 5 | CEP com 7 números | "Confira o CEP: são 8 números.", sem consulta (USR 17.11) |
| 6 | Escolher uma foto que a verificação reprova e tocar em "Criar conta" logo depois da reprovação | Etapa Perfil com "Escolher outra foto" e "Continuar sem foto" (USR 17.16); concluir sem foto |
| 7 | Concluir com foto em verificação; forçar a reprovação; fechar e abrir o app | Pop-up do USR 17.21 uma vez; "Agora não" fecha e ele não volta para a mesma foto |
| 8 | Desligar a rede na Revisão e tocar em "Criar conta" | Alerta do USR 17.19, dados mantidos, "Tentar novamente" |

## Conferência com o Figma

Cada tela contra os frames USR 17.01 a 17.22 da página SPEC 017 — AUTOCADASTRO, pelo MCP do Figma; resultado tela por tela na descrição do PR.
