# Plano de implementação: Validação de CNPJ, CEP e telefone

**Branch da spec**: `docs/SPEC-021-validacao-de-cnpj-cep-e-telefone` | **Data**: 2026-11-24 | **Spec**: [spec.md](spec.md)

**Entrada**: especificação da funcionalidade em `specs/021-validacao-de-cnpj-cep-e-telefone/spec.md`

**Observação**: este arquivo é do Tech Lead (ADR-039, item 4): as decisões técnicas da funcionalidade ficam aqui. Uma dúvida do dev durante a implementação indica que o plano precisa de ajuste.

## Resumo

O CNPJ da propriedade passa a ter dígito verificador e a aceitar o formato com letras da Receita Federal. O CEP e o telefone da propriedade e do usuário passam a ter formato validado, igual no aplicativo, no Serviço de Estrutura Organizacional e no Serviço de Usuários, e os valores são gravados sem máscara. A recusa é o HTTP 400 `VALIDATION_ERROR` com o campo e o motivo (DOC-062).

A abordagem técnica (detalhada na [pesquisa](research.md)):

- um módulo de funções puras no `sura-common` faz a normalização e a validação dos três campos para os dois serviços (D1 a D5);
- os schemas HTTP do `org-api` e do `users-api` usam esse módulo, e a resposta de erro ganha `details.reason` nesses campos (D6);
- o aplicativo ganha um módulo folha com as mesmas regras, usado pelos formulários e pelos mocks (D9);
- uma tabela única de casos de teste, em [contracts/regras-de-formato.md](contracts/regras-de-formato.md), vale para o Python e para o JavaScript (D10).

Não há migração, coluna nova nem dependência nova.

## Contexto técnico

**Linguagem e versão**: Python 3.12 (`org-api`, `users-api` e `sura-common`); JavaScript no aplicativo React Native com Expo (`apps/mobile`).

**Dependências principais**: FastAPI e Pydantic v2, já usados nos serviços; Jest com `jest-expo` no aplicativo. Nenhuma dependência nova.

**Armazenamento**: PostgreSQL de cada serviço (ADR-001), sem migração. As colunas atuais comportam as formas gravadas (pesquisa, D8, e [modelo de dados](data-model.md)).

**Testes**: pytest em `tests/unit`, `tests/contract` e `tests/integration` dos serviços e em `tests/unit` do `sura-common`; Jest no aplicativo.

**Plataforma alvo**: serviços em contêineres gerenciados (ADR-002); aplicativo Android e iOS.

**Partes afetadas**: `packages/python/sura-common`, `services/org-api`, `services/users-api` e `apps/mobile`; contratos de Estrutura Organizacional e de Usuários; redação do ADR-033.

**Metas de desempenho**: a validação é local, sem chamada externa nem acesso ao banco, e não altera o tempo de resposta das operações. A consulta de CNPJ deixa de chamar a BrasilAPI quando o CNPJ é inválido.

**Restrições**: LGPD, porque o telefone é dado pessoal: o valor recusado nunca vai para a resposta nem para o log (ADR-011). No aplicativo, a validação funciona sem conexão.

**Escala e escopo**: 3 campos (CNPJ, CEP e telefone), 5 operações (`createProperty`, `updateProperty`, `lookupCompanyByDocument`, `completeMyRegistration` e `updateMyProfile`), 2 serviços e 2 formulários do aplicativo (propriedade e autocadastro).

## Verificação da constituição

*BLOQUEIO: precisa passar antes da pesquisa da Fase 0. Confira de novo depois do desenho da Fase 1.*

| Princípio | Situação | Como é atendido |
| --- | --- | --- |
| I. Spec primeiro | Passa | `spec.md` esclarecido em 2026-11-24, sem `[NEEDS CLARIFICATION]`; spec e plano no PR da branch `docs/SPEC-021-…`, antes do código |
| II. Contrato primeiro e compatível | Passa | Os dois contratos são alterados neste PR (veja abaixo). `details.reason` é acréscimo à resposta (ADR-011, evolução). As entradas passam a recusar valores antes aceitos, o que seria mão única se houvesse cliente publicado; não há homologação nem produção (resposta da pergunta 1 do `/speckit-clarify`), e o aplicativo já envia o telefone com `+55`, que continua aceito. `camelCase`, `/api/v1` e respostas de autorização sem mudança (ADR-010, ADR-012 e ADR-019) |
| III. Serviços donos dos próprios dados | Passa, com justificativa | Nenhum acesso entre bancos. O `sura-common` recebe funções puras de formato, sem banco, rede ou regra de um serviço só: a regra é transversal e decidida para os dois módulos (DOC-062; pesquisa, D1) |
| IV. Segurança, autorização e LGPD | Passa | Sem mudança de autenticação ou de permissão. Valor recusado fora da resposta e do log. A BrasilAPI continua recebendo só o CNPJ (ADR-033) |
| V. Auditoria e observabilidade | Passa | Sem evento novo. A auditoria do perfil passa a registrar o telefone já normalizado. O log de validação não leva o valor |
| VI. Testes em camadas | Passa | Unitários no `sura-common` e nos schemas, contrato nas 5 operações, integração da unicidade do CNPJ com letras, Jest no aplicativo; tabela única de casos (D10) |
| VII. Telas e estados | Passa, com pedido à UX/UI | Os estados e frames estão na spec. O teclado do campo de CNPJ com letras é decisão da UX/UI e não bloqueia o backend (D9) |
| VIII. Clientes sem regra de negócio | Passa | O aplicativo valida só para dar resposta rápida; vale a regra do servidor (FR-006) |
| IX. Simplicidade | Passa | Sem serviço, dependência, tabela ou migração nova; um módulo pequeno em cada lado |

**Depois do desenho da Fase 1**: a verificação continua igual. O desenho não acrescentou nada além do que está acima.

## Contratos e decisões do acervo

- **Contratos** (alterados neste PR):
  - [Contrato OpenAPI de Estrutura Organizacional](../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml): `document`, `zipCode` e `phone` de `PropertyInput` e `PropertyUpdateInput`, com o padrão e a regra; o parâmetro `document` de `lookupCompanyByDocument`, com a mesma regra; as descrições de `Property` e `CompanyLookup` na forma gravada; os exemplos de CNPJ corrigidos para valores com dígito verificador válido; `details.reason` na resposta `ValidationError`; `createProperty` e `updateProperty` continuam `AJUSTE_APROVADO`, e `lookupCompanyByDocument` passa a `AJUSTE_APROVADO`.
  - [Contrato OpenAPI de Usuários](../../docs/04-contratos/openapi/usuarios.openapi.yaml): `phone` de `RegistrationInput` e `ProfileUpdateInput`, com o padrão e a regra, sem o `PENDENTE`; `Address.postalCode` aceitando máscara na entrada; exemplos de telefone na forma gravada; `details.reason` na resposta `ValidationError`; `completeMyRegistration` e `updateMyProfile` passam a `AJUSTE_APROVADO`, e a pendência de telefone sai de `completeMyRegistration`.
  - A regra de comportamento comum aos dois lados está em [contracts/regras-de-formato.md](contracts/regras-de-formato.md), que não substitui os contratos oficiais.
- **ADRs vigentes seguidos**: ADR-001, ADR-010, ADR-011, ADR-012, ADR-019, ADR-021, ADR-027 e ADR-033.
- **Ainda neste PR, antes do merge** (pesquisa, D11): no ADR-033, "14 dígitos" passa a "14 caracteres" (D7). Não há regra de negócio nem ADR novos: as regras ficam na spec e nos contratos (FR-008; ADR-039, item 6).
- **Conflitos com outros PRs abertos** (AGENTS.md, "Como agir", item 5):
  - PR #153 (SPEC-017, Autocadastro): o FR-012 deixa a validação do telefone em aberto, e a spec diz que o contrato de Usuários não muda. Resolução recomendada: a SPEC-017 aponta para esta spec no FR-012 e passa a dizer que o telefone e o CEP do contrato mudam pela SPEC-021.
  - PR #144 (SPEC-005, Propriedades): sem conflito de regra; se o plano dela alterar `PropertyInput` ou `PropertyUpdateInput`, o segundo PR a receber merge resolve o conflito de texto no contrato.

## Estrutura do projeto

### Documentação (desta funcionalidade)

```text
specs/021-validacao-de-cnpj-cep-e-telefone/
├── spec.md
├── plan.md                     # Este arquivo
├── research.md                 # Fase 0: decisões técnicas D1 a D11
├── data-model.md               # Fase 1: campos afetados e formas gravadas
├── quickstart.md               # Fase 1: guia de validação
├── contracts/
│   └── regras-de-formato.md    # Fase 1: regra comum e tabela de casos de teste
├── checklists/
│   └── requirements.md
└── tasks.md                    # Fase 2 (/speckit-tasks)
```

### Código-fonte (raiz do repositório)

```text
packages/python/sura-common/
├── src/sura_common/formats/          # novo: normalização, validação, motivos e lista de DDDs
└── tests/unit/                       # tabela de casos de contracts/regras-de-formato.md

services/org-api/
├── src/org_api/
│   ├── api/schemas/property.py       # document, zipCode e phone com o sura_common.formats
│   ├── api/errors.py                 # details.reason
│   ├── domain/company.py             # padrão do CNPJ da consulta e normalização
│   └── infrastructure/clients/brasilapi_company_provider.py   # aceita o CNPJ com letras
└── tests/
    ├── unit/                         # schemas de propriedade e da consulta
    ├── contract/                     # createProperty, updateProperty e lookupCompanyByDocument
    └── integration/                  # unicidade do CNPJ com letras

services/users-api/
├── src/users_api/
│   ├── api/self_registration.py      # phone e AddressInput.postalCode com o sura_common.formats
│   ├── api/errors.py                 # details.reason
│   └── domain/registration.py        # padrão do CEP do autocadastro
└── tests/
    ├── unit/
    └── contract/                     # completeMyRegistration e updateMyProfile

apps/mobile/src/
├── services/validation/brazilian-formats.js        # novo: mesmas regras do servidor
├── services/users/user-input.js                     # delega telefone e CEP ao módulo novo
├── services/properties/properties-service.mock.js   # mock com as regras novas
├── services/users/users-service.mock.js             # mock com as regras novas
├── services/mocks/fixtures/                         # CNPJs dos dados de exemplo com DV válido
├── features/properties/property-form-model.js       # CNPJ com letras, CEP e telefone
└── features/first-access/registration-form-model.js
```

**Decisão de estrutura**: as regras ficam uma vez no servidor (`sura_common.formats`) e uma vez no aplicativo (`brazilian-formats.js`), e a tabela de casos de [contracts/regras-de-formato.md](contracts/regras-de-formato.md) mantém os dois iguais. Os serviços só ligam as regras aos schemas e à resposta de erro.

## Ordem de entrega

1. Neste PR (`docs/SPEC-021-…`): spec, plano, contratos e o ajuste do ADR-033.
2. No PR de implementação (`feat/SPEC-021-…`), na ordem: `sura_common.formats` e seus testes; `org-api` e `users-api`, que podem ser feitos em paralelo; aplicativo e mocks; README do `sura-common` e a linha do `sura-common` na tabela "Organização do monorepo" do `AGENTS.md`.
3. Os serviços entram antes do aplicativo, para que o aplicativo nunca envie o que o servidor ainda não aceita (ADR-011, evolução). Aqui isso importa no CNPJ com letras.

## Pendências que não bloqueiam o plano

- **UX/UI**: teclado e máscara do campo de CNPJ com letras (pesquisa, D9). Peça à UX/UI como tarefa no Suricato, ou registre na aba Decisões, com a resposta recomendada: teclado de texto com letras maiúsculas automáticas e a máscara `XX.XXX.XXX/XXXX-XX` aplicada a letras e números. Até a resposta, o resto da entrega segue.
- **Fora do escopo, com impacto**: a busca da lista de propriedades por CNPJ (`search` de `listProperties`) só reconhece CNPJ com números (`document_digits` em `services/org-api/src/org_api/domain/search_text.py`) e não encontra o CNPJ com letras. Resolução recomendada: uma spec de continuação, porque muda o comportamento da busca.

## Acompanhamento de complexidade

Sem violações a justificar. O uso do `sura-common` para regra de formato está justificado no princípio III da verificação acima e na pesquisa (D1).
