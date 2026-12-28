# Pesquisa: Validação de CNPJ, CEP e telefone

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-11-24

As decisões de produto já estão na spec e na DOC-062 da aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes). Este documento registra as decisões técnicas do plano, que são do Tech Lead (ADR-039, item 4), com a situação do código em `dev` conferida em 2026-11-24.

## Situação atual do código

| Ponto | Hoje | Arquivo |
| --- | --- | --- |
| CNPJ da propriedade | `^\d{14}$`, sem dígito verificador e sem letras | `services/org-api/src/org_api/api/schemas/property.py` |
| CNPJ da consulta | Máscara posicional só com dígitos | `services/org-api/src/org_api/domain/company.py` |
| Adaptador da BrasilAPI | Recusa documento que não tem 14 dígitos; trata 4xx como "não encontrado" | `services/org-api/src/org_api/infrastructure/clients/brasilapi_company_provider.py` |
| CEP da propriedade | Texto de 1 a 16 caracteres | `services/org-api/src/org_api/api/schemas/property.py` |
| Telefone da propriedade | Texto opcional de até 32 caracteres | `services/org-api/src/org_api/api/schemas/property.py` |
| CEP do usuário | `^[0-9]{8}$`, sem hífen | `services/users-api/src/users_api/domain/registration.py` |
| Telefone do usuário | Texto não vazio, com `PENDENTE` | `services/users-api/src/users_api/api/self_registration.py` |
| Erro de validação | `VALIDATION_ERROR` com `details.field`, sem o motivo | `api/errors.py` de cada serviço |
| Aplicativo, propriedade | CNPJ conta 14 dígitos, CEP conta 8, telefone exige 10 dígitos ou mais; campo de CNPJ com teclado numérico | `apps/mobile/src/features/properties/property-form-model.js` e `components/PropertyDataStep/index.jsx` |
| Aplicativo, autocadastro | Telefone `^[1-9]{2}\d{8,9}$`, enviado como `+55` mais os dígitos; CEP com ou sem hífen | `apps/mobile/src/services/users/user-input.js` e `features/first-access/registration-form-model.js` |
| Mocks do aplicativo | Repetem as regras atuais do servidor | `apps/mobile/src/services/properties/properties-service.mock.js` e `services/users/users-service.mock.js` |
| Banco | `properties.document` `String(14)` único, `zip_code` `String(16)`, `phone` `String(32)`; `users.phone` `Text`, `address_postal_code` `String(8)` | modelos de cada serviço |

## D1 — Onde fica o validador no servidor

- **Decisão**: um módulo novo no `sura-common`, `packages/python/sura-common/src/sura_common/formats/`, com funções puras de normalização e validação de CNPJ, CEP e telefone, uma exceção com o motivo da recusa e a lista de DDDs. O `org-api` e o `users-api` usam o módulo nos schemas HTTP.
- **Motivo**: a regra é transversal (DOC-062; a spec é do módulo Transversal) e precisa dar o mesmo resultado nos dois serviços (SC-005). Uma cópia em cada serviço duplicaria a lista de 67 DDDs e o cálculo do CNPJ, que divergiriam com o tempo. O módulo não tem banco, rede nem regra de um serviço só, o que respeita o princípio III da constituição.
- **Alternativas descartadas**: copiar o validador no `domain/` de cada serviço (divergência e testes em dobro); criar um serviço de validação (chamada de rede para uma função pura, contra o princípio IX).
- **Impacto**: a descrição do `sura-common` na tabela "Organização do monorepo" do `AGENTS.md` e o README do pacote passam a citar a validação de formatos, no PR de implementação.

## D2 — Normalização da entrada

- **Decisão**: uma única normalização para os três campos, aplicada antes da validação.
  1. Retirar os caracteres de máscara: espaço, `.`, `/`, `-`, `(` e `)`.
  2. Telefone: retirar o prefixo `+55` quando o texto começa com `+55`. Um `+` seguido de outro código de país é recusado com `invalid_format`.
  3. CNPJ: passar as letras a maiúsculas.
  4. Qualquer outro caractere que sobrar torna o valor inválido (`invalid_format`).
- **Motivo**: cumpre o caso de borda da spec (máscara, espaços e pontuação aceitos) e o FR-004 (CEP com ou sem hífen) com uma regra só, igual à que o aplicativo já usa (retirar a máscara e contar os caracteres).
- **Alternativa descartada**: padrões posicionais por campo, como o atual do CNPJ da consulta (`12.345.678/0001-90`). Recusariam espaços e máscaras parciais que a spec aceita.
- **Fora do escopo**: as consultas de endereço por CEP (`lookupAddressByPostalCode` e `lookupPropertyAddressByPostalCode`) mantêm o padrão do ADR-027 (`^[0-9]{5}-?[0-9]{3}$`).

## D3 — CNPJ

- **Decisão**: depois da normalização, o CNPJ tem 14 caracteres. As 12 primeiras posições aceitam `0-9` e `A-Z`; as 2 últimas, os dígitos verificadores, só `0-9`. O valor de cada caractere é o código ASCII menos 48 (`0`=0 … `9`=9, `A`=17 … `Z`=42). Cada dígito verificador é calculado em módulo 11, com pesos de 2 a 9 da direita para a esquerda (primeiro DV: `5,4,3,2,9,8,7,6,5,4,3,2`; segundo: `6,5,4,3,2,9,8,7,6,5,4,3,2`); resto menor que 2 dá 0, e os outros restos dão 11 menos o resto. Com só números, o cálculo é o tradicional. Um CNPJ com os 14 caracteres iguais é recusado mesmo que o cálculo confira (`00000000000000` confere).
- **Motivos da recusa**: tamanho ou caractere fora do formato, `invalid_format`; dígito verificador que não confere, ou todos os caracteres iguais, `invalid_check_digit`.
- **Exemplos conferidos**: `46905193000120` (só números) e `12ABC34501DE35` (com letras, exemplo da Receita Federal) são válidos; `12345678000190`, usado hoje nos exemplos do contrato, é inválido (o DV certo é `95`).
- **Gravação**: os 14 caracteres, sem máscara e em maiúsculas. A coluna `String(14)` comporta o formato com letras, e a unicidade continua valendo porque a forma gravada é única.

## D4 — Telefone

- **Decisão**: depois da normalização, o telefone tem 10 dígitos (fixo: DDD + 8) ou 11 (celular: DDD + 9, com o terceiro dígito igual a 9) (DOC-062, q4). O DDD está na lista oficial da Anatel, com 67 códigos (resposta da pergunta 3 do `/speckit-clarify`), que fica em [contracts/regras-de-formato.md](contracts/regras-de-formato.md).
- **Ordem das verificações e motivos**: primeiro o formato (caracteres, quantidade, `9` do celular e prefixo de país), com `invalid_format`; depois o DDD, com `invalid_area_code`.
- **Gravação**: só os dígitos, sem o código do país. O fixo não tem restrição no primeiro dígito (opção C da pergunta 3 descartada).
- **Registro**: a regra e a lista de DDDs ficam na spec e nos contratos, sem ADR (D11), e o código cita a SPEC-021 e a DOC-062.

## D5 — CEP

- **Decisão**: depois da normalização, 8 dígitos (DOC-062, q3, e ADR-027). Outro tamanho ou caractere dá `invalid_format`. A existência não é verificada (FR-009); o CEP `00000000` tem formato válido.
- **Gravação**: os 8 dígitos. No `users-api`, o `postalCode` passa a aceitar hífen e máscara na entrada; hoje só aceita os 8 dígitos.

## D6 — Motivo da recusa na resposta de erro

- **Decisão**: o erro continua sendo HTTP 400 `VALIDATION_ERROR` (ADR-011; DOC-062, q5), com `details.field` e, nos campos desta spec, o acréscimo de `details.reason`, com um dos valores `invalid_format`, `invalid_check_digit` ou `invalid_area_code`. O valor recebido nunca aparece. Na implementação, o validador do schema levanta um `PydanticCustomError` cujo tipo é o motivo, e o `validation_error_response` de cada serviço acrescenta `reason` quando o tipo é um dos três.
- **Motivo**: a DOC-062, q5, pede o campo e o motivo, e o ADR-011 diz que o erro identifica "a razão da recusa". Acrescentar um campo a `details` é compatível (ADR-011, "Evolução dentro da mesma versão"). Os valores seguem a convenção de enumerações minúsculas do contrato.
- **Alternativas descartadas**: um código de erro por motivo, como `INVALID_CNPJ` (o catálogo só cria código novo quando o cliente trata o erro de outro jeito, e a DOC-062, q5, pede o erro padrão); só `details.field` (não atende à q5).
- **Fora do escopo**: os demais campos do sistema continuam só com `details.field`. A falta do motivo neles é uma divergência do ADR-011 que existia antes desta spec.

## D7 — Consulta de empresa por CNPJ (ADR-033)

- **Decisão**: `lookupCompanyByDocument` aplica a mesma validação (FR-003), inclusive ao CNPJ com letras, e recusa o inválido sem chamar a BrasilAPI. O CNPJ válido segue para a BrasilAPI com os 14 caracteres em maiúsculas. O adaptador deixa de exigir 14 dígitos e passa a exigir o CNPJ já validado. Não está confirmado que a BrasilAPI já aceita CNPJ com letras. Se ela recusar ou não encontrar, o adaptador já trata a resposta 4xx como "não encontrado" (`COMPANY_NOT_FOUND`), e o colaborador digita o nome, como prevê o ADR-033.
- **Ajuste no acervo**: o texto "14 dígitos" do ADR-033 passa a "14 caracteres" neste PR. É uma correção de redação, sem mudar a decisão do ADR.
- **Alternativa descartada**: não consultar a BrasilAPI quando o CNPJ tem letras. Perderia a sugestão quando o provedor passar a aceitar o formato, e o "não encontrado" já cobre o caso.

## D8 — Registros já gravados

- **Decisão**: sem migração e sem mudança de schema (FR-010; resposta da pergunta 1 do `/speckit-clarify`). As respostas devolvem o valor gravado como está, e os schemas de resposta do contrato não ganham `pattern`.
- **Consequência**: a edição de propriedade é um `PUT` que substitui a propriedade inteira, com CNPJ e CEP obrigatórios. Uma propriedade antiga com CNPJ ou CEP fora da regra precisa ser corrigida na primeira edição, e o telefone também, quando reenviado. No perfil (`PATCH`), só os campos enviados são validados. Como não há homologação nem produção, isso só afeta dados de desenvolvimento.

## D9 — Aplicativo

- **Decisão**: um módulo folha novo, `apps/mobile/src/services/validation/brazilian-formats.js`, com a mesma normalização, as mesmas regras, a mesma lista de DDDs e os mesmos motivos do servidor. Ele é usado pelos formulários de propriedade e de autocadastro e pelos mocks de propriedades e de usuários, para que o mock responda como o serviço (ADR-021). O `user-input.js` passa a delegar `isValidPhone` e `isValidPostalCode` ao módulo novo, para não mudar quem os importa.
- **CNPJ com letras**: `maskDocument` e a conversão do formulário de propriedade deixam de descartar letras e passam a usar a normalização do módulo novo, com as letras em maiúsculas.
- **Telefone do autocadastro**: o aplicativo continua enviando `+55` mais os dígitos, o que a regra aceita (resposta da pergunta 2).
- **Mensagens**: os textos atuais continuam ("Informe um CNPJ válido.", "Informe um CEP válido.", "Informe um telefone válido.", "Informe um telefone com DDD." e "CEP inválido. Confira os números digitados."). O texto de cada mensagem é da UX/UI (spec, "Estados das telas").
- **Pedido à UX/UI, que não bloqueia o backend**: o campo de CNPJ usa hoje o teclado numérico (`keyboardType="number-pad"`), que não permite digitar letras. O tipo de teclado e a máscara do campo com letras são decisão de tela. Resposta recomendada: teclado de texto com letras maiúsculas automáticas e a máscara `XX.XXX.XXX/XXXX-XX` aplicada a letras e números.
- **Perfil**: o aplicativo ainda não tem a tela de edição de perfil; a validação do telefone e do CEP no perfil entra no aplicativo quando essa tela existir.

## D10 — Testes

- **Decisão**: uma tabela única de casos válidos e inválidos, com o motivo esperado, em [contracts/regras-de-formato.md](contracts/regras-de-formato.md). Os testes do `sura-common` (pytest) e do aplicativo (Jest) implementam a tabela inteira, o que garante o SC-005. Os serviços têm testes unitários dos schemas e testes de contrato das cinco operações. O `org-api` tem um teste de integração da unicidade do CNPJ com letras: `12abc34501de35` e `12ABC34501DE35` são a mesma propriedade.
- **Testes atuais que mudam**: `services/org-api/tests/contract/test_company_lookup_contract.py` usa o CNPJ `12345678000190`, de dígito verificador inválido, e passa a usar `12345678000195`; `services/users-api/tests/contract/test_self_registration_contract.py` confere o telefone gravado como `+5541999998888`, que passa a `41999998888`. Os dados de exemplo dos mocks do aplicativo também precisam de CNPJs com dígito verificador válido.
- **Alternativa descartada**: um arquivo JSON de casos compartilhado entre Python e JavaScript. O aplicativo teria de ler um arquivo fora de `apps/mobile`, o que exige configurar o Metro e o Jest para uma economia pequena.

## D11 — O que entra no PR da spec e do plano

Pelo FR-008 e pelo princípio II da constituição, este PR leva, além da spec e do plano:

- os contratos de Estrutura Organizacional e de Usuários, alterados (veja [plan.md](plan.md), "Contratos e decisões do acervo");
- a correção de redação do ADR-033 (D7).

**Sem regra de negócio nem ADR novos.** As regras ficam na spec e nos contratos, que já as registram citando a DOC-062. No trabalho novo, o `spec.md` substitui a Feature Spec, e só contratos e ADRs de mão única continuam em `docs/` (ADR-039, item 6). Copiar as regras para as [Regras de Negócio — Estrutura Organizacional](../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md) criaria uma segunda fonte, e nenhuma regra atual de lá trata desses formatos. A DOC-062 não é de mão única, então a regra do telefone também não vira ADR, e a q7 dela deve ser reaberta com essa resposta (spec, "Esclarecimentos"). Decisão de Eduardo Kipper em 2026-11-24.
