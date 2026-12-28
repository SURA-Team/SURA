# Guia de validação: Edição e reativação de usuário

**Spec**: [spec.md](spec.md) | **Casos de teste**: [contracts/casos-de-teste-de-reativacao.md](contracts/casos-de-teste-de-reativacao.md)

Roteiro para conferir, de ponta a ponta, que a entrega atende aos cenários de aceite. As regras ficam nos contratos e no [modelo de dados](data-model.md).

## Pré-requisitos

- O código da SPEC-015 nesta pilha, já implementado (pontos de ligação e peças de tela), e o ADR-056.
- Dependências locais no ar pelo Docker Compose, conforme o [README](../../README.md) e o ADR-022; `auth-api`, `users-api` e `org-api` rodando, com a migração nova do `users-api` aplicada (`alembic upgrade head`) e o catálogo registrado (`python -m users_api.register_permission_catalog`). Como incluir permissão não invalida o cache do `admin` (research D7), reinicie o Redis local ou espere o cache vencer.
- Pessoas de teste: um `admin`; uma com `users.users.reactivate` e `users.users.read` sem escopo e sem `users.personalData.read`; uma com `users.users.read` sem `users.users.reactivate`. Crie os perfis em `createRole`, no ambiente local.
- Um usuário inativo que já entrou no aplicativo com senha definitiva e tinha o `admin`; um cargo com perfil e um sem perfil. O e-mail sai pelo remetente local configurado na Auth API.

## Verificações automáticas

Os testes de integração rodam só com `USERS_TEST_POSTGRES_URL` e `AUTH_TEST_POSTGRES_URL` apontando para bancos vazios e descartáveis; sem elas, são pulados, e a descrição do PR diz se rodaram.

```bash
python -m ruff check services/users-api/src services/users-api/tests
python -m ruff check services/auth-api/src services/auth-api/tests
python -m pytest services/users-api
python -m pytest services/auth-api
npm --prefix apps/mobile test
npm --prefix apps/mobile run lint
npx --yes @redocly/cli@latest lint docs/04-contratos/openapi/usuarios.openapi.yaml docs/04-contratos/openapi/autenticacao-e-acessos.openapi.yaml
```

## Roteiro manual

| Passo | Ação | Resultado esperado |
| --- | --- | --- |
| 1 | Como `admin`, abrir o detalhe do inativo | "Reativar usuário" no fim (USR 15.38) |
| 2 | Tocar, escolher propriedade, setor e cargo e confirmar | USR 16.04, 16.05, 16.07, 16.08 e 16.09; cronometrar: até 2 minutos (SC-001) |
| 3 | Abrir o detalhe de novo | Ativo, só com o vínculo novo; nenhuma responsabilidade de antes |
| 4 | Conferir o e-mail recebido | Textos da seção "E-mail da reativação" do `spec.md`, sem falar em convite |
| 5 | No aparelho, entrar com a senha de antes | Resposta neutra de e-mail ou senha incorretos |
| 6 | Entrar com a senha temporária | Troca obrigatória; depois, a tela inicial com as permissões do novo cargo, sem o `admin` |
| 6a | Reativar um usuário inativado antes de concluir o autocadastro e entrar com a senha temporária | "Cadastro pendente" no detalhe; depois da troca da senha, o autocadastro abre e, concluído, o usuário fica ativo |
| 7 | Reativar um usuário ativo pela API, com a mesma pessoa | 409 `USER_INVALID_STATE`, nada muda |
| 8 | Derrubar a `auth-api` e reativar outro inativo; subir de novo e tocar em "Tentar novamente" | USR 16.13, usuário inativo; depois, conclui uma vez só e chega um e-mail só |
| 9 | Desligar a internet do aparelho e confirmar | USR 16.16, nada registrado |
| 10 | Como a pessoa sem `users.users.reactivate`, abrir o inativo | Sem o botão |
| 11 | Convidar o e-mail do inativo como `admin` e como a pessoa sem `users.personalData.read` | Aviso do USR 15.30; o `admin` vê "Reativar usuário", que abre o detalhe; a outra pessoa vê o aviso sem o botão |
| 12 | Cargo sem perfil no formulário | Recusa junto ao campo Cargo, com o texto do convite; o usuário continua inativo (DEC-108 q2) |
| 13 | Comparar cada tela com o frame, em 390 px | Uma linha por frame na descrição do PR |
