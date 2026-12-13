# Modelo de dados: Propriedades — detalhe, edição, inativação, CEP e situação

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-02

Só o que muda. Os campos completos estão no [Contrato OpenAPI de Estrutura Organizacional](../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml) (`Property`, `PropertyInput`, `PropertyUpdateInput`, `PropertyAddressLookup`); as decisões estão na [pesquisa](research.md).

## Propriedade (tabela `properties` do `org-api`)

Sem coluna nova e sem mudança de estrutura. Muda o que é aceito e gravado:

| Campo | Antes | Depois | Fonte |
| --- | --- | --- | --- |
| `status` | `active`, `implementation` ou `inactive`; escolhido no cadastro e aceito na edição | `active` ou `inactive`; o cadastro grava `active`, a edição não muda, e só `inactivateProperty` e `activateProperty` mudam | ADR-037; pesquisa, D1 |
| `region` (não é coluna) | derivada de `state_code`, sem vocabulário no contrato | a mesma derivação, com os valores de `PropertyRegion`: `north`, `northeast`, `center_west`, `southeast` e `south` | DOC-060; pesquisa, D3 |
| `address_line` | texto composto pelo aplicativo | sem mudança: continua um texto só, no formato `<logradouro>, <número>, <complemento> — <bairro>` | DOC-058; pesquisa, D7 |
| `zip_code` | 8 dígitos (SPEC-021) | sem mudança | SPEC-021 |
| `version` | sobe a cada escrita | também sobe na migração de situação | ADR-017; pesquisa, D2 |

### Transições de situação

```text
(cadastro) ──► active ──inactivateProperty──► inactive
                 ▲                                │
                 └──────────activateProperty──────┘
```

A edição não muda a situação, e `status` no corpo de `createProperty` ou `updateProperty` é recusado com HTTP 400 `VALIDATION_ERROR`.

### Migração de dados `20261202_org052a_property_status_active_only`

| Situação antes | Depois | Efeitos |
| --- | --- | --- |
| `implementation` | `active` | `version + 1`, `updated_at` da migração e um evento de auditoria `PropertyUpdated` por propriedade, com `userId` nulo e `metadata.origin = "ADR-037"` |
| `active` ou `inactive` | sem mudança | nenhum |
| Segunda execução | sem mudança | nenhum evento novo |

O `downgrade` não reverte, porque não há como saber quais propriedades eram Em implantação (ADR-037).

## Resultado da consulta de CEP (`PropertyAddressLookup`)

Não é gravado. Vem do ViaCEP, pelo `org-api`, só para preencher o formulário:

| Campo | Preenche no formulário | Estado do campo depois de encontrado |
| --- | --- | --- |
| `postalCode` | CEP | editável; mudar o CEP faz nova consulta |
| `stateCode` | Estado | bloqueado, se veio preenchido |
| `city` | Cidade | bloqueado, se veio preenchido |
| `street` | Logradouro | bloqueado, se veio preenchido; editável, se veio vazio (CEP geral de cidade) |
| `district` | Bairro | bloqueado, se veio preenchido; editável, se veio vazio |
| (não vem) | Número e Complemento | editáveis |

Respostas: 200 com o endereço; 400 `VALIDATION_ERROR` com CEP fora do formato da SPEC-021, sem chamar o ViaCEP; 404 `ADDRESS_NOT_FOUND` com CEP não encontrado, ViaCEP sem resposta no tempo limite, com o circuito aberto ou recusando a consulta; 403 sem `structures.properties.create` nem `structures.properties.update`.

## Opções do formulário (`getPropertyFormOptions`)

| Campo | Antes | Depois |
| --- | --- | --- |
| `types` | Hotel e Sede | sem mudança |
| `statuses` | Ativa e Em implantação (fora do contrato) | sai (ADR-037, item 4) |
| `states` | 27 UFs | sem mudança |
| `regions` | devolvido pelo `org-api`, fora do contrato | no contrato: Norte, Nordeste, Centro-Oeste, Sudeste e Sul, sempre todas e nessa ordem (DOC-060, q4 a q6) |

## Estado do formulário de edição no aplicativo

Não é gravado; é o que o aplicativo guarda enquanto a edição está aberta.

| Dado | Uso |
| --- | --- |
| Versão aberta e `ETag` | base da edição e do `If-Match` (ADR-017) |
| Valores do formulário | o rascunho de quem edita, por seção |
| `addressLine` lido | reenviado sem mudança enquanto a seção Endereço não é salva com alteração (pesquisa, D7) |
| Referência do endereço | o `addressLine` lido, mostrado na seção Endereço quando o texto não passa na ida e volta |
| Versão atual depois do 412 | a lida de novo com `getProperty`, com o `ETag` novo; base de "Ver alterações" e das escolhas descartar e revisar (pesquisa, D10) |

## Bloqueio da inativação (409 `PROPERTY_HAS_LINKED_USERS`)

| Dado do erro | O que o pop-up mostra |
| --- | --- |
| `details.linkedUsersCount` | quantidade de usuários a transferir ou inativar |
| `details.effects.pendingInvitationsCount` | quantidade, separada, de convites pendentes que seriam cancelados; sem `details.effects`, a linha não aparece |
| (propriedade da tela) | `propertyId` do parâmetro de rota de "Ver colaboradores" |
