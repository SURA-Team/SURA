---

description: "Lista de tarefas para implementar a validação de CNPJ, CEP e telefone"
---

# Tarefas: Validação de CNPJ, CEP e telefone

**Entrada**: documentos de desenho em `specs/021-validacao-de-cnpj-cep-e-telefone/`

**Tarefa no Suricato**: SPEC-021. Esta lista é o checklist interno dessa tarefa e não gera tarefas no Suricato nem arquivos em `docs/09-tasks/` (ADR-039, item 5).

**Pré-requisitos**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/regras-de-formato.md](contracts/regras-de-formato.md) e [quickstart.md](quickstart.md)

**Testes**: cada cenário de aceite do spec.md tem ao menos uma tarefa de teste automatizado. Quando o cenário não puder ser automatizado, a tarefa descreve a verificação manual, e o resultado vai na descrição do PR (princípio VI da constituição).

**Organização**: as tarefas são agrupadas por história de usuário, para que cada história possa ser implementada e testada de forma independente. As regras dos três campos ficam num módulo só em cada lado (pesquisa, D1 e D9), por isso esse módulo está na Fase 2, e cada história liga as regras aos seus campos.

## Formato: `[ID] [P?] [História] Descrição`

- **[P]**: pode rodar em paralelo (arquivos diferentes, sem dependências)
- **[História]**: história de usuário a que a tarefa pertence (US1 a US4)
- Os casos de teste citados como "tabela" são os de [contracts/regras-de-formato.md](contracts/regras-de-formato.md), "Casos de teste"

---

## Fase 1: Preparação

**Objetivo**: conhecer o estado dos testes antes de mexer no código

- [x] T001 Rodar a linha de base da `quickstart.md`, seção 1 (ruff e pytest do `sura-common`, do `org-api` e do `users-api`; `npm test` e `npm run lint` em `apps/mobile/`) e anotar na descrição do PR #156 as falhas que já existem antes desta spec, para não confundi-las com regressões

---

## Fase 2: Base (pré-requisitos que bloqueiam)

**Objetivo**: as regras de formato, iguais no servidor e no aplicativo, e o motivo da recusa na resposta de erro

**⚠️ CRÍTICO**: nenhuma história de usuário começa antes de esta fase terminar

### Testes da base

> Escreva estes testes primeiro e confirme que eles falham antes da implementação.

- [x] T002 [P] Testes unitários com todas as linhas da tabela (CNPJ, CEP e telefone, com a forma gravada ou o motivo esperado) em `packages/python/sura-common/tests/unit/formats/test_formats.py`
- [x] T003 [P] Testes do aplicativo com todas as linhas da tabela, as mesmas do T002, em `apps/mobile/src/services/validation/__tests__/brazilian-formats.test.js`
- [x] T004 [P] Teste unitário de `validation_error_response` do `org-api`: com um erro de tipo `invalid_format`, `invalid_check_digit` ou `invalid_area_code`, `details` traz `field` e `reason`; com outro tipo, só `field`; o valor recebido nunca aparece, em `services/org-api/tests/unit/test_ValidationErrorReason.py`
- [x] T005 [P] Teste unitário equivalente ao T004 para o `users-api`, incluindo `details.field` igual a `address.postalCode` no campo aninhado, em `services/users-api/tests/unit/test_ValidationErrorReason.py`

### Implementação da base

- [x] T006 Criar o módulo `packages/python/sura-common/src/sura_common/formats/` com funções puras, sem Pydantic, banco ou rede: a normalização (pesquisa, D2), as validações de CNPJ (D3), CEP (D5) e telefone (D4), a lista de 67 DDDs e uma exceção com o motivo (`invalid_format`, `invalid_check_digit` ou `invalid_area_code`) que nunca guarda nem mostra o valor recebido. Cobre [data-model.md](data-model.md) `Propriedade.document`, `Propriedade.zipCode`, `Propriedade.phone`, `Usuário.phone` e `Usuário.address.postalCode`. O cálculo do dígito verificador pode partir de `services/org-api/src/org_api/domain/cnpj.py` da branch local `feat/TASK-ORG-055-validacoes`, que usa os mesmos pesos (depende de T002)
- [x] T007 [P] Em `services/org-api/src/org_api/api/errors.py`, `validation_error_response` acrescenta `details.reason` quando o tipo do primeiro erro é um dos três motivos (pesquisa, D6) (depende de T004)
- [x] T008 [P] Em `services/users-api/src/users_api/api/errors.py`, o mesmo do T007 (depende de T005)
- [x] T009 [P] Criar o módulo folha `apps/mobile/src/services/validation/brazilian-formats.js`, com a mesma normalização, as mesmas regras, a mesma lista de DDDs e os mesmos motivos do T006 (pesquisa, D9) (depende de T003)

**Ponto de verificação**: T002 e T003 passam com a mesma tabela (SC-005); T004 e T005 passam. As histórias já podem começar em paralelo.

---

## Fase 3: História de usuário 1 - CNPJ da propriedade com dígito verificador válido (Prioridade: P1) 🎯 MVP

**Objetivo**: recusar o CNPJ com dígito verificador errado ou com todos os caracteres iguais e aceitar o CNPJ com letras, no cadastro, na edição e na consulta de empresa

**Teste independente**: cadastrar uma propriedade com CNPJ de dígito verificador errado e ver a recusa; cadastrar com `46905193000120` e com `12abc34501de35` e ver os dois aceitos (spec, história 1)

### Testes da história de usuário 1

- [x] T010 [P] [US1] Teste unitário dos schemas `PropertyInput` e `PropertyUpdateInput` com o `document` válido com e sem máscara e com letras minúsculas, e recusado por `invalid_format` e por `invalid_check_digit`, em `services/org-api/tests/unit/test_PropertySchemas.py` (cenários 1, 3 e 5)
- [x] T011 [P] [US1] Testes de contrato de `createProperty` e `updateProperty`: CNPJ inválido dá HTTP 400 `VALIDATION_ERROR` com `details` `{ "field": "document", "reason": "invalid_check_digit" }` e sem o CNPJ no corpo; CNPJ válido com máscara e com letras é gravado sem máscara e em maiúsculas, em `services/org-api/tests/contract/test_properties_contract.py` (cenários 2, 3 e 5; SC-001 e SC-004)
- [x] T012 [P] [US1] Teste de contrato de `lookupCompanyByDocument`: CNPJ inválido dá HTTP 400 sem chamar a BrasilAPI; CNPJ com letras vai à BrasilAPI em maiúsculas; troca do CNPJ de exemplo `12345678000190` por `12345678000195` (pesquisa, D10), em `services/org-api/tests/contract/test_company_lookup_contract.py` (FR-003)
- [x] T013 [P] [US1] Teste de integração: `12abc34501de35` e depois `12ABC34501DE35` resultam em `PROPERTY_ALREADY_EXISTS` no segundo cadastro, em `services/org-api/tests/integration/test_PostgresPropertyDocumentWithLetters.py` (cenário 4)
- [x] T014 [P] [US1] Testes do aplicativo: CNPJ com dígito verificador inválido ou com todos os caracteres iguais é indicado no campo, bloqueia o envio e não dispara a consulta do nome; CNPJ com letras minúsculas é convertido a maiúsculas, em `apps/mobile/src/features/properties/__tests__/property-form-model.test.js` (cenários 1 e 5)

### Implementação da história de usuário 1

- [x] T015 [US1] Ligar `document` de `PropertyInput` e `PropertyUpdateInput` ao `sura_common.formats`, levantando `PydanticCustomError` com o motivo como tipo, em `services/org-api/src/org_api/api/schemas/property.py` ([data-model.md](data-model.md) `Propriedade.document`) (depende de T006, T007 e T010)
- [x] T016 [US1] Aplicar a mesma validação ao parâmetro `document` da consulta, devolvendo o CNPJ na forma gravada, em `services/org-api/src/org_api/domain/company.py` e na rota da consulta (pesquisa, D7) (depende de T006 e T012)
- [x] T017 [US1] Fazer o adaptador da BrasilAPI aceitar o CNPJ já validado, com letras, em `services/org-api/src/org_api/infrastructure/clients/brasilapi_company_provider.py`, e ajustar `services/org-api/tests/unit/test_BrasilApiCompanyProvider.py` e `services/org-api/tests/unit/test_CompanyLookupService.py` (pesquisa, D7)
- [x] T018 [US1] Trocar por CNPJs válidos, sem mudar o que cada teste confere, os CNPJs sem dígito verificador válido dos testes do `org-api` que passam pelos schemas HTTP: `services/org-api/tests/contract/test_properties_contract.py`, `test_properties_search_contract.py`, `test_properties_job_titles_count_contract.py` e `test_users_api_contract.py`, na mesma pasta. Os testes de repositório e de domínio, que não passam pelo schema, podem manter os valores atuais
- [x] T019 [P] [US1] No aplicativo, `maskDocument` e a conversão do formulário deixam de descartar letras e usam a normalização do `brazilian-formats.js`, e a validação do CNPJ passa a ele, em `apps/mobile/src/features/properties/property-form-model.js` (pesquisa, D9) (depende de T009 e T014)
- [x] T020 [P] [US1] Mock de propriedades com as regras novas do CNPJ, na criação, na edição e na consulta de empresa, em `apps/mobile/src/services/properties/properties-service.mock.js`, e CNPJs com dígito verificador válido nos dados de exemplo de `apps/mobile/src/services/mocks/fixtures/` (25 dos 30 CNPJs de lá são inválidos hoje) e nos 2 de `apps/mobile/src/features/properties/__tests__/property-form-model.test.js` (ADR-021) (depende de T009)
- [ ] T021 [US1] Teclado do campo de CNPJ em `apps/mobile/src/features/properties/components/PropertyDataStep/index.jsx`, conforme a resposta da UX/UI (pesquisa, D9). **Bloqueada** até a resposta; a recomendação do plano é teclado de texto com letras maiúsculas automáticas e a máscara `XX.XXX.XXX/XXXX-XX` aplicada a letras e números

**Ponto de verificação**: a história 1 funciona sozinha, com o CNPJ só com números; o CNPJ com letras digitado no aparelho depende do T021.

---

## Fase 4: História de usuário 2 - Telefone com formato definido (Prioridade: P1)

**Objetivo**: o mesmo formato de telefone do Brasil na propriedade, no autocadastro e no perfil, gravado só com os dígitos, sem o código do país

**Teste independente**: enviar telefones válidos e inválidos no autocadastro e no cadastro de propriedade e ver que só os válidos são aceitos, com a mesma regra nos dois lugares (spec, história 2)

### Testes da história de usuário 2

- [x] T022 [P] [US2] Teste unitário dos schemas de propriedade com o `phone` válido (fixo, celular, com máscara e com `+55`), vazio ou ausente sem erro, e recusado por `invalid_format` e por `invalid_area_code`, em `services/org-api/tests/unit/test_PropertySchemas.py` (cenários 3 e 4)
- [x] T023 [P] [US2] Testes de contrato de `createProperty` e `updateProperty` com o `phone` recusado (`details.field` `phone` e `details.reason`, sem o valor no corpo) e gravado só com os dígitos, em `services/org-api/tests/contract/test_properties_contract.py` (cenários 2, 3 e 4)
- [x] T024 [P] [US2] Teste unitário de `RegistrationInput` e `ProfileUpdateInput` com o `phone` válido e recusado pelos dois motivos, em `services/users-api/tests/unit/test_Registration.py` (cenários 3 e 5)
- [x] T025 [P] [US2] Teste de contrato de `completeMyRegistration`: `41899998888` dá HTTP 400 com `details` `{ "field": "phone", "reason": "invalid_format" }` e sem o valor no corpo; `+5541999998888` é gravado como `41999998888` (hoje o teste confere `+5541999998888`; pesquisa, D10), em `services/users-api/tests/contract/test_self_registration_contract.py` (cenários 2 e 3)
- [x] T026 [P] [US2] Teste de contrato de `updateMyProfile`: o telefone alterado segue a mesma regra; um `PATCH` só com `birthDate`, num usuário com telefone antigo fora da regra, dá HTTP 200 e devolve o valor como foi gravado (FR-010), em `services/users-api/tests/contract/test_update_my_profile_contract.py` (cenário 5)
- [x] T027 [P] [US2] Testes do aplicativo: no autocadastro, `(20) 99999-8888` mostra "Informe um telefone com DDD." e bloqueia o avanço; no cadastro de propriedade, telefone fora do formato é indicado e vazio é aceito, em `apps/mobile/src/features/first-access/__tests__/first-access-models.test.js` e `apps/mobile/src/features/properties/__tests__/property-form-model.test.js` (cenários 1 e 4)

### Implementação da história de usuário 2

- [x] T028 [P] [US2] Ligar `phone` de `PropertyInput` e `PropertyUpdateInput` ao `sura_common.formats`, só quando houver valor, em `services/org-api/src/org_api/api/schemas/property.py` ([data-model.md](data-model.md) `Propriedade.phone`) (depende de T006, T007 e T022; mesmo arquivo do T015, então em sequência com ele)
- [x] T029 [P] [US2] Ligar `phone` de `RegistrationInput` e `ProfileUpdateInput` ao `sura_common.formats` e retirar a observação de `PENDENTE` da docstring, em `services/users-api/src/users_api/api/self_registration.py` ([data-model.md](data-model.md) `Usuário.phone`) (depende de T006, T008 e T024)
- [x] T030 [US2] Ajustar os dados de teste do `users-api` que gravam o telefone com `+55` à forma gravada nova, em `services/users-api/tests/integration/test_PostgresSelfProfile.py` e nos testes de contrato do T025 e do T026
- [x] T031 [P] [US2] No aplicativo, `isValidPhone` de `apps/mobile/src/services/users/user-input.js` passa a delegar ao `brazilian-formats.js`, sem mudar quem o importa, e o formulário de propriedade valida o telefone pelo mesmo módulo em `apps/mobile/src/features/properties/property-form-model.js`; o autocadastro continua enviando `+55` mais os dígitos (pesquisa, D9) (depende de T009 e T027)
- [x] T032 [P] [US2] Mocks com a regra nova do telefone: `apps/mobile/src/services/users/users-service.mock.js` grava sem o `+55`, e `apps/mobile/src/services/properties/properties-service.mock.js` valida o telefone da propriedade (ADR-021) (depende de T009)

**Ponto de verificação**: a história 2 funciona sozinha; o critério de telefone da TASK-USER-029 fica destravado.

---

## Fase 5: História de usuário 3 - CEP com o mesmo formato em todos os pontos de entrada (Prioridade: P2)

**Objetivo**: CEP com 8 dígitos, com ou sem máscara, gravado só com os dígitos, na propriedade e no endereço do usuário

**Teste independente**: enviar CEP de 7 dígitos, de 9 dígitos, com letras e válido à propriedade e ao usuário e ver a recusa ou a aceitação (spec, história 3)

### Testes da história de usuário 3

- [x] T033 [P] [US3] Teste unitário dos schemas de propriedade com o `zipCode` válido com e sem hífen, `00000000` aceito, e recusado por `invalid_format`, em `services/org-api/tests/unit/test_PropertySchemas.py` (cenários 1, 4 e 5)
- [x] T034 [P] [US3] Testes de contrato de `createProperty` e `updateProperty` com o `zipCode` recusado (`details.field` `zipCode` e `details.reason`) e gravado com os 8 dígitos, em `services/org-api/tests/contract/test_properties_contract.py` (cenários 3 e 4)
- [x] T035 [P] [US3] Teste unitário de `AddressInput` com `80010-000` aceito e gravado como `80010000`, e `8001A000` recusado, em `services/users-api/tests/unit/test_Registration.py` (cenário 4)
- [x] T036 [P] [US3] Testes de contrato de `completeMyRegistration` e `updateMyProfile` com `address.postalCode` recusado (`details.field` `address.postalCode`) e com `80010-000` gravado como `80010000`, em `services/users-api/tests/contract/test_self_registration_contract.py` e `services/users-api/tests/contract/test_update_my_profile_contract.py` (cenários 3 e 4)
- [x] T037 [P] [US3] Testes do aplicativo: no cadastro de propriedade e no autocadastro, CEP sem 8 dígitos é indicado e não dispara a consulta ao ViaCEP; CEP de formato válido que o ViaCEP não encontra é aceito com o endereço digitado, em `apps/mobile/src/features/properties/__tests__/property-form-model.test.js` e `apps/mobile/src/features/first-access/__tests__/first-access-models.test.js` (cenários 1, 2 e 5)

### Implementação da história de usuário 3

- [x] T038 [US3] Ligar `zipCode` de `PropertyInput` e `PropertyUpdateInput` ao `sura_common.formats`, em `services/org-api/src/org_api/api/schemas/property.py` ([data-model.md](data-model.md) `Propriedade.zipCode`) (depende de T006, T007 e T033; mesmo arquivo do T015 e do T028)
- [x] T039 [US3] Ligar `postalCode` de `AddressInput` ao `sura_common.formats`, aceitando máscara na entrada, em `services/users-api/src/users_api/api/self_registration.py` e `services/users-api/src/users_api/domain/registration.py` ([data-model.md](data-model.md) `Usuário.address.postalCode`) (depende de T006, T008 e T035; mesmo arquivo do T029). As consultas de endereço por CEP continuam com o padrão do ADR-027 (pesquisa, D2)
- [x] T040 [P] [US3] No aplicativo, `isValidPostalCode` de `apps/mobile/src/services/users/user-input.js` passa a delegar ao `brazilian-formats.js`, e o formulário de propriedade valida o CEP pelo mesmo módulo em `apps/mobile/src/features/properties/property-form-model.js` (depende de T009 e T037)
- [x] T041 [P] [US3] Mocks de propriedades e de usuários com a regra nova do CEP, em `apps/mobile/src/services/properties/properties-service.mock.js` e `apps/mobile/src/services/users/users-service.mock.js` (ADR-021) (depende de T009)

**Ponto de verificação**: a história 3 funciona sozinha.

---

## Fase 6: História de usuário 4 - Regras e erros registrados nos contratos (Prioridade: P2)

**Objetivo**: os contratos trazem o padrão, a regra e o erro de cada campo, citando a DOC-062

**Teste independente**: conferir nos contratos o padrão, a regra e o código de erro de cada campo, sem `PENDENTE` no telefone do contrato de Usuários (spec, história 4)

Os contratos e o ADR-033 já foram alterados nesta branch, no commit `3655e1e3`, antes do código (princípio II da constituição).

- [x] T042 [US4] Contrato de Estrutura Organizacional com `document`, `zipCode` e `phone` de `PropertyInput` e `PropertyUpdateInput`, o `document` de `lookupCompanyByDocument` e `details.reason`, citando a DOC-062, em `docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml` (cenários 1 e 2)
- [x] T043 [US4] Contrato de Usuários com `phone` de `RegistrationInput` e `ProfileUpdateInput`, sem o `PENDENTE`, `Address.postalCode` aceitando máscara, exemplos na forma gravada e `details.reason`, em `docs/04-contratos/openapi/usuarios.openapi.yaml` (cenário 3; SC-006)
- [x] T044 [US4] "14 dígitos" passa a "14 caracteres" em `docs/02-arquitetura/adrs/ADR-033-consulta-de-empresa-por-cnpj-com-brasilapi.md` (pesquisa, D7)
- [x] T045 [US4] Ao fim da implementação, conferir que os testes de contrato do T011, T012, T023, T025, T026, T034 e T036 batem com os dois contratos e que o `x-sura-status` de `createProperty`, `updateProperty`, `lookupCompanyByDocument`, `completeMyRegistration` e `updateMyProfile` passa de `AJUSTE_APROVADO` a `IMPLEMENTADO`. Feito em 2026-11-25: `lookupCompanyByDocument`, `completeMyRegistration` e `updateMyProfile` voltam a `IMPLEMENTADO`; `createProperty` e `updateProperty` continuam `AJUSTE_APROVADO`, porque o `org-api` ainda não segue o ADR-037 (TASK-ORG-052: `status` fora do corpo, só `active` e `inactive`, e `If-Match` obrigatório na edição)

**Ponto de verificação**: contratos sincronizados com o código (Definição de Pronto).

---

## Fase 7: Acabamento e assuntos transversais

- [x] T046 [P] Teste que confere que o log da recusa de validação não contém o valor de CNPJ, CEP ou telefone, no `org-api` e no `users-api`, junto dos testes do T004 e do T005 (SC-004; princípio IV)
- [x] T047 [P] Documentar o `sura_common.formats` em `packages/python/sura-common/README.md`, que ainda não existe, e atualizar a descrição do `sura-common` na tabela "Organização do monorepo" do `AGENTS.md` (pesquisa, D1)
- [ ] T048 Rodar a `quickstart.md` inteira: seção 1 (testes automatizados), seção 2 (ponta a ponta no ambiente local) e seção 3 (aplicativo, em modo mock e em modo API, inclusive sem conexão) e registrar o resultado das verificações manuais na descrição do PR #156 (princípio VI)
- [ ] T049 Passar o PR #156 de rascunho a pronto para revisão e pedir a revisão cruzada a um dev que não seja o dono da spec, conforme o campo Revisores da SPEC-021 no Suricato

---

## Dependências e ordem de execução

### Dependências entre fases

- **Preparação (Fase 1)**: sem dependências
- **Base (Fase 2)**: depende da Preparação; bloqueia todas as histórias
- **Histórias 1, 2 e 3 (Fases 3 a 5)**: dependem só da Base e podem seguir em paralelo; a ordem por prioridade é US1 → US2 → US3
- **História 4 (Fase 6)**: os contratos já estão feitos; o T045 depende das histórias 1 a 3
- **Acabamento (Fase 7)**: depende das histórias 1 a 3

### Pontos de atenção na ordem

- **Arquivos compartilhados entre histórias**: `services/org-api/src/org_api/api/schemas/property.py` (T015, T028 e T038), `services/users-api/src/users_api/api/self_registration.py` (T029 e T039), `services/org-api/tests/unit/test_PropertySchemas.py` e `services/org-api/tests/contract/test_properties_contract.py`, além dos arquivos do aplicativo. Essas tarefas não rodam em paralelo entre si.
- **Serviços antes do aplicativo**: o aplicativo não pode enviar o que o servidor ainda não aceita (plano, "Ordem de entrega", item 3). Na prática, isso vale para o CNPJ com letras: T019 e T021 só entram depois do T015 e do T016.
- **T021** fica bloqueada até a resposta da UX/UI e não impede o resto da entrega.

### Dentro de cada história

- Testes primeiro, falhando antes da implementação
- Schemas e domínio do servidor antes do aplicativo e dos mocks
- História concluída e testada antes de passar à próxima prioridade

---

## Exemplo de paralelismo: história de usuário 2

```bash
# Testes da história 2, em arquivos diferentes:
Tarefa: "T022 Teste unitário dos schemas de propriedade com o phone"
Tarefa: "T024 Teste unitário de RegistrationInput e ProfileUpdateInput com o phone"
Tarefa: "T025 Teste de contrato de completeMyRegistration"
Tarefa: "T027 Testes do aplicativo no autocadastro e na propriedade"

# Implementação no org-api e no users-api, em paralelo:
Tarefa: "T028 phone de PropertyInput e PropertyUpdateInput"
Tarefa: "T029 phone de RegistrationInput e ProfileUpdateInput"
```

---

## Estratégia de implementação

### MVP primeiro

1. Fase 1 (Preparação) e Fase 2 (Base)
2. Fase 3 (história 1, CNPJ) → parar e validar
3. Fase 4 (história 2, telefone), que destrava a TASK-USER-029

### Entrega incremental

1. Base pronta → regras iguais no servidor e no aplicativo
2. História 1 → CNPJ validado
3. História 2 → telefone validado
4. História 3 → CEP igual em todos os pontos de entrada
5. História 4 e Acabamento → contratos conferidos, documentação e quickstart

## Observações

- Uma só branch e um só PR (#156), com commits pequenos por tarefa ou grupo de tarefas (ADR-039, item 3)
- O código cita a SPEC-021 e a DOC-062 nos comentários das regras (pesquisa, D4)
- A branch local `feat/TASK-ORG-055-validacoes` segue regras anteriores à DOC-062 completa (recusa máscara e `+55`, não confere a lista de DDDs, tem migrações que tiram a máscara dos dados gravados e não tem `details.reason`). Só o cálculo do dígito verificador do CNPJ e parte dos casos de teste servem de ponto de partida; as migrações não entram, porque contrariam o FR-010
- Fora do escopo, com impacto: a busca da lista de propriedades por CNPJ com letras (plano, "Pendências que não bloqueiam o plano")
