# Guia de validação: Validação de CNPJ, CEP e telefone

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-11-24

Este guia mostra como conferir que a funcionalidade está pronta. As regras e os casos de teste estão em [contracts/regras-de-formato.md](contracts/regras-de-formato.md); os campos afetados, no [modelo de dados](data-model.md).

## Pré-requisitos

- Ambiente local do [README.md](../../README.md), com o Python 3.12 do `.venv` e as dependências dos serviços instaladas (ADR-022).
- Dependências do aplicativo instaladas em `apps/mobile/`, conforme o [`apps/mobile/AGENTS.md`](../../apps/mobile/AGENTS.md).

## 1. Testes automatizados

Na raiz do repositório:

```bash
python -m ruff check packages/python/sura-common services/org-api/src services/org-api/tests services/users-api/src services/users-api/tests
python -m pytest packages/python/sura-common
python -m pytest services/org-api
python -m pytest services/users-api
```

Em `apps/mobile/`:

```bash
npm test
npm run lint
```

Resultado esperado: tudo verde, incluindo:

- os testes do `sura-common` e os do aplicativo com todas as linhas da tabela de casos de [contracts/regras-de-formato.md](contracts/regras-de-formato.md);
- os testes de contrato de `createProperty`, `updateProperty`, `lookupCompanyByDocument`, `completeMyRegistration` e `updateMyProfile` com um valor válido e um recusado de cada campo, conferindo `details.field` e `details.reason` e que o valor enviado não aparece no corpo da resposta;
- o teste de integração do `org-api` em que `12abc34501de35` e `12ABC34501DE35` resultam em `PROPERTY_ALREADY_EXISTS` no segundo cadastro.

## 2. Conferência de ponta a ponta no ambiente local

Suba o ambiente com o Docker Compose do [README.md](../../README.md) e entre com um usuário que tenha `structures.properties.create`.

| Ação | Resultado esperado |
| --- | --- |
| `createProperty` com `document` `46905193000121` | HTTP 400, `VALIDATION_ERROR`, `details` `{ "field": "document", "reason": "invalid_check_digit" }`, sem o CNPJ na resposta |
| `createProperty` com `document` `12.abc.345/01de-35`, `zipCode` `80010-000` e `phone` `+55 (41) 99999-8888` | HTTP 201; `getProperty` devolve `12ABC34501DE35`, `80010000` e `41999998888` |
| `createProperty` com `phone` `20999998888` | HTTP 400, `details.reason` `invalid_area_code` |
| `lookupCompanyByDocument` com `document=46905193000121` | HTTP 400 sem chamada à BrasilAPI (nenhuma linha de saída para a BrasilAPI no log do `org-api`) |
| `lookupCompanyByDocument` com `document=12ABC34501DE35` | HTTP 200 com o nome sugerido, ou `COMPANY_NOT_FOUND` se a BrasilAPI ainda não reconhecer CNPJ com letras (pesquisa, D7) |
| `completeMyRegistration` com `phone` `41899998888` | HTTP 400, `details` `{ "field": "phone", "reason": "invalid_format" }` |
| `completeMyRegistration` com `address.postalCode` `80010-000` e `phone` `+5541999998888` | HTTP 200; `getMyProfile` devolve `80010000` e `41999998888` |
| `updateMyProfile` só com `birthDate`, num usuário com telefone antigo fora da regra | HTTP 200: o telefone não enviado não é validado (FR-010) |

## 3. Conferência no aplicativo

No aplicativo, em modo mock e em modo API:

- no cadastro de propriedade, um CNPJ com o último dígito trocado é indicado no campo antes do envio e não dispara a consulta do nome;
- o CNPJ com letras pode ser digitado e é aceito (depende da resposta da UX/UI sobre o teclado do campo; veja a pesquisa, D9);
- no autocadastro, o telefone `(20) 99999-8888` mostra "Informe um telefone com DDD." e bloqueia o avanço;
- sem conexão, as mesmas indicações aparecem, porque a validação é feita no aparelho.

O resultado das verificações manuais vai na descrição do PR de implementação (princípio VI da constituição).
