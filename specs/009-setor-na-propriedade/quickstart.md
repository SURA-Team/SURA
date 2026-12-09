# Validação de ponta a ponta: Setor dentro da propriedade

Roteiro para conferir as histórias 1 e 2 depois da implementação. O ambiente local segue o [README](../../README.md) e o ADR-022; os casos automatizados estão em [contracts/casos-de-teste.md](contracts/casos-de-teste.md).

## Pré-requisitos

- Dependências locais no ar:
  ```bash
  docker compose --env-file infra/compose/.env -f infra/compose/docker-compose.yml up -d --build
  ```
- Migrações aplicadas no `org-api` (`20261201_spec009a_property_sector_managers`) e no `users-api` (`20261201_spec009a_official_link_sector_index`).
- Uma propriedade ativa do tipo hotel, com um setor do tipo que tenha pelo menos 6 colaboradores ativos, 1 convite pendente e um segundo setor sem ninguém; um colaborador de outro setor; usuário `admin` para os testes.
- Aplicativo no modo API: `EXPO_PUBLIC_USE_MOCKS=false` e `EXPO_PUBLIC_API_BASE_URL` conforme a tabela do README.

## Verificações automatizadas

```bash
python -m ruff check services/org-api/src services/org-api/tests services/org-api/alembic
python -m pytest services/org-api
python -m ruff check services/users-api/src services/users-api/tests
python -m pytest services/users-api
cd apps/mobile && npm test && npm run lint
```

Os testes de integração com PostgreSQL rodam com `ORG_TEST_POSTGRES_URL` definido no `org-api` e com a variável equivalente no `users-api`. Esperado: todos verdes; as falhas de lint já conhecidas do aplicativo, listadas no README dele, não aumentam.

## Roteiro manual

| Passo | Ação | Resultado esperado |
| --- | --- | --- |
| 1 | Abrir a propriedade no aplicativo | O setor sem ninguém não aparece; o setor com colaboradores aparece em chip |
| 2 | Tocar no setor | PROP 09.03 com "Com colaboradores", "vale o responsável da propriedade", 5 colaboradores com nome e cargo e os cargos; sem "Inativar" nem "Exportar dados" |
| 3 | Tocar em "Ver todos" | Lista de 10 em 10, com o total igual ao do detalhe |
| 4 | Abrir "Editar responsável", buscar 2 pessoas, marcar uma como principal e salvar | O detalhe mostra os 2, com o principal; o log do `org-api` traz `PropertySectorManagersReplaced` só com identificadores |
| 5 | Em outro aparelho, repetir a edição com a tela aberta antes do passo 4 | Aviso de conflito (412) e recarga da lista |
| 6 | Transferir o principal para outro setor pelo fluxo de Usuários e reabrir o detalhe | O outro responsável vira o principal; o log traz `PropertySectorManagersEnded` com `userTransferred` e o `operationId` da transferência |
| 7 | Parar o `users-api` e reabrir o detalhe | O detalhe abre sem nomes e sem contagem; salvar a edição mostra serviço indisponível |
| 8 | Entrar com um perfil sem `structures.propertySectorManagers.update` | O detalhe abre sem "Editar responsável" |
| 9 | Transferir os colaboradores para outra propriedade, inativar a propriedade e reabrir o setor ([DEC-058](https://suricatotask.lovable.app/decisoes), q5) | Sem responsáveis; a troca é recusada com a mensagem de propriedade inativa |
| 10 | Desligar a rede do aparelho | Estado offline, sem permitir salvar |
