# Guia de validação: Propriedades — detalhe, edição, inativação, CEP e situação

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-02

Este guia mostra como conferir que a funcionalidade está pronta. As decisões estão na [pesquisa](research.md); os dados, no [modelo de dados](data-model.md); as regras do aplicativo e seus casos de teste, em [contracts/regras-do-aplicativo.md](contracts/regras-do-aplicativo.md).

## Pré-requisitos

- Ambiente local do [README.md](../../README.md), com o Python 3.12 do `.venv` e as dependências dos serviços instaladas (ADR-022).
- Dependências do aplicativo instaladas em `apps/mobile/`, conforme o [`apps/mobile/AGENTS.md`](../../apps/mobile/AGENTS.md).
- Os testes automatizados não saem para a internet: o ViaCEP é substituído por um dublê do transporte HTTP (ADR-027).

## 1. Testes automatizados

Na raiz do repositório:

```bash
python -m ruff check services/org-api/src services/org-api/tests
python -m pytest services/org-api
```

Em `apps/mobile/`:

```bash
npm test
npm run lint
```

Resultado esperado: tudo verde, incluindo:

| Área | O que os testes conferem | Cenários |
| --- | --- | --- |
| `org-api`, contrato | `createProperty` cadastra `active` e recusa `status` com 400; `updateProperty` recusa `status` com 400 e não grava; nenhuma resposta traz `implementation`; `getPropertyFormOptions` devolve `types`, `states` e `regions`, sem `statuses` | História 1, cenários 1, 2 e 5; história 5, cenário 1 |
| `org-api`, contrato | `GET /properties/address-lookup`: 200 com o endereço; 400 com CEP fora do formato, sem chamar o ViaCEP; 404 `ADDRESS_NOT_FOUND` com CEP não encontrado, tempo limite e circuito aberto; 403 sem as duas permissões; 200 com só uma delas | História 2, cenários 1, 3, 4 e 6 |
| `org-api`, integração | a migração passa `implementation` a `active`, sobe a versão, grava um evento de auditoria por propriedade e não muda nada na segunda execução | História 1, cenário 3 |
| `org-api`, unidade | região derivada do estado para as 27 UFs; regras de responsável e reativação só com Ativa e Inativa | História 1, cenário 6; história 5, cenário 2 |
| Aplicativo | cadastro sem situação; edição com situação só para leitura e o texto do frame; mock recusa `status` | História 1, cenários 1, 2 e 4 |
| Aplicativo | consulta de CEP pelo `properties-service`; estados encontrado, buscando, não encontrado e inválido; abrir a seção não consulta | História 2, cenários 1 a 5 |
| Aplicativo | tabela da seção 1 de `contracts/regras-do-aplicativo.md`; `addressLine` lido reenviado ao salvar outra seção | História 2, cenários 7 e 8 |
| Aplicativo | tabela da seção 3: bloqueio com as duas quantidades e "Ver colaboradores" com `propertyId`; lista de usuários aberta com o filtro | História 3, cenários 5 e 6 |
| Aplicativo | tabela da seção 2: campos, valores e as escolhas descartar e revisar | História 4, cenários 5 e 9 |
| Aplicativo | filtro de Região com as opções de `regions`, "Todas as regiões" primeiro, e só o campo indisponível quando as opções falham | História 5, cenários 1 e 3 |
| Aplicativo | telefone e e-mail do detalhe chamam `tel:` e `mailto:` | História 3, cenário 2 |

## 2. Migração no banco local

Com o ambiente local no ar:

```bash
docker compose --env-file infra/compose/.env -f infra/compose/docker-compose.yml exec postgres psql -U <usuário do org-api> -d <banco do org-api> -c "update properties set status = 'implementation' where id = (select id from properties limit 1);"
```

Rode a migração de novo no contêiner do `org-api`. O `up` não a roda, porque a versão já está na head; o downgrade não muda nada:

```bash
docker compose --env-file infra/compose/.env -f infra/compose/docker-compose.yml exec org-api alembic downgrade 20261023_user017b
docker compose --env-file infra/compose/.env -f infra/compose/docker-compose.yml exec org-api alembic upgrade head
```

Confira:

- `select count(*) from properties where status = 'implementation'` devolve 0;
- a propriedade alterada voltou a `active`, com a versão maior;
- o log do `org-api` tem um evento `PropertyUpdated` com `metadata.origin` `ADR-037` para ela;
- rodar as migrações de novo não gera evento novo.

O usuário e o banco do `org-api` estão em `infra/compose/.env`.

## 3. Consulta de CEP contra o ViaCEP real

Com o `org-api` no ar e um token de quem tem `structures.properties.update`:

```bash
curl -s -H "Authorization: Bearer <token>" "http://localhost:8080/api/v1/properties/address-lookup?postalCode=80010-000"
curl -s -H "Authorization: Bearer <token>" "http://localhost:8080/api/v1/properties/address-lookup?postalCode=00000000"
curl -s -H "Authorization: Bearer <token>" "http://localhost:8080/api/v1/properties/address-lookup?postalCode=8001"
```

Resultado esperado: 200 com o endereço de Curitiba; 404 `ADDRESS_NOT_FOUND`; 400 `VALIDATION_ERROR`. Sem internet, o primeiro também responde 404, e o cadastro segue à mão (SC-003).

## 4. Verificação manual no aplicativo

No modo de mock e no modo API, com o perfil Administrador:

1. Cadastrar uma propriedade: não há campo de situação, e ela aparece Ativa na lista. Na etapa Endereço, informar um CEP existente, um inexistente e um incompleto e conferir os estados da linha "Cadastro — Endereço" da spec.
2. Editar a propriedade: em Dados gerais, o tipo está bloqueado e a situação aparece só para leitura, com "A situação muda apenas por Inativar ou Reativar.".
3. Na seção Endereço de uma propriedade com endereço fora do formato, os campos aparecem vazios, com o endereço atual como referência. Salvar a seção Contato mantém o endereço; salvar a seção Endereço o substitui.
4. Abrir a mesma propriedade em dois aparelhos, salvar em um e depois no outro: aparece "Edição em conflito"; "Ver alterações" mostra os campos com os valores anterior e novo; "revisar" mantém o que foi digitado sobre a versão atual.
5. Inativar uma propriedade com colaboradores: o bloqueio mostra os usuários e, separados, os convites; "Ver colaboradores" abre a lista de usuários filtrada pela propriedade. No modo API, os convites só aparecem depois da SPEC-010.
6. No detalhe, tocar no telefone e no e-mail abre a ligação e o e-mail.
7. Na lista, o filtro "Região" mostra "Todas as regiões", Norte, Nordeste, Centro-Oeste, Sudeste e Sul.

Os estados visuais da tabela "Telas e estados" da spec que não têm teste automatizado são conferidos assim, e o resultado vai na descrição do PR (princípio VI).
