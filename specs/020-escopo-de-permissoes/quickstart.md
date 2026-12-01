# Guia de validação: Escopo das permissões no backend e no aplicativo

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Casos**: [contracts/casos-de-teste-do-escopo.md](contracts/casos-de-teste-do-escopo.md)

Como conferir, de ponta a ponta, que a entrega cumpre a spec. Os resultados esperados de cada caso estão na tabela de casos de teste; aqui ficam os passos.

## Pré-requisitos

- Ambiente local do [ADR-022 — Ambiente de desenvolvimento local](../../docs/02-arquitetura/adrs/ADR-022-ambiente-de-desenvolvimento-local.md), com o Docker Compose de `infra/` e os serviços `auth-api`, `users-api`, `org-api` e `files-api` rodando, conforme o [README da raiz](../../README.md).
- Python 3.12 com as dependências de cada serviço, e Node com as dependências de `apps/mobile`.

## 1. Testes automatizados

```bash
python -m pytest services/users-api
python -m pytest services/org-api
python -m pytest services/files-api
npm --prefix apps/mobile test
```

Esperado: tudo verde, inclusive os testes de contrato de cada operação da tabela de casos com os perfis SE, PR, ST e SV. Os testes de integração rodam com `USERS_TEST_POSTGRES_URL` e a variável equivalente do `org-api`, quando configuradas.

## 2. Catálogo registrado

1. Registre os catálogos, como na implantação: `python -m org_api.register_permission_catalog` e o comando equivalente do `users-api`.
2. Com um usuário `admin`, consulte `listPermissions` (`GET /api/v1/permissions`).

Esperado: os `allowedScopes` iguais à tabela do [modelo de dados](data-model.md) (SC-004).

## 3. Perfis com escopo

A carga local (`seed_local.py` do `users-api`) só concede permissões sem escopo. Para a validação manual:

1. Com o `admin`, crie dois perfis por `createRole` e conceda a eles, por `replaceRolePermissions`:
   - **Gerente de propriedade**: `users.users.read`, `users.links.read` e `structures.properties.read`, com `property`;
   - **Líder de setor**: `users.users.read`, com `sector`.

   Acrescente aos dois perfis `structures.sectors.read` e `structures.jobTitles.read`, sem escopo, e ao **Líder de setor** `structures.properties.read`, com `property`: a lista e o detalhe de usuários buscam os nomes do vínculo em Estrutura Organizacional com o token de quem consulta, e sem essas leituras respondem 403 com `structures.sectors.read` ou `structures.properties.read` (comportamento anterior à spec, visto na validação de 2026-11-26 e no QA de 2026-12-01).
2. Dê esses perfis, por `replaceUserRoles`, a dois usuários ativos com vínculo em `property-1` / `sector-reception`.
3. Dê o perfil **Gerente de propriedade** a um terceiro usuário, sem vínculo oficial.
4. Tente conceder `structures.sectors.read` com `property`. Esperado: 400 (FR-008).

## 4. Backend com os perfis

Com o token de cada usuário do passo 3, repita os casos de Usuários e de Estrutura Organizacional da tabela de casos de teste, por `curl` ou pelo cliente HTTP de sua preferência, contra `http://localhost:<porta>/api/v1`.

Confira em especial:

- a lista de usuários e o `pagination.totalItems` do gerente e do líder (SC-002);
- 403 para o usuário sem vínculo em todas as consultas (FR-011);
- `listPropertyManagers` com e sem `propertyId`;
- com o `users-api` parado, uma consulta do gerente ao `org-api` responde 503, e a do `admin` só falha nas operações que dependem do `users-api` (FR-005).

## 5. Aplicativo

Rode o aplicativo apontando para o ambiente local (`apps/mobile/README.md`) e entre com cada usuário do passo 3 e com o `admin`.

Esperado:

- "Enviar arquivo" só aparece para quem tem `files.files.create` (SC-005);
- as ações de propriedade fora do alcance não aparecem;
- ao retirar a permissão de um perfil com a tela aberta, a ação seguinte mostra o aviso "Sem permissão para esta ação" (SC-006);
- com o `auth-api` parado, nenhuma ação protegida aparece, e a tela mostra o estado de erro (FR-022);
- em Vínculos, com o `admin`, o estado de erro do aviso de administrador único aparece quando a consulta falha (SC-007). Simule a falha parando o `users-api` depois de abrir o aplicativo.

Os resultados da verificação manual vão na descrição do PR da spec (constituição, VI).
