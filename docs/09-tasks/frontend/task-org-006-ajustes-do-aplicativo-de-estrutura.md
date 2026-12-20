---
tipo: task
status: aprovado
identificador: TASK-ORG-006
modulo: estrutura-organizacional
area: frontend
atualizado_em: 2026-10-20
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-20
tags:
  - tipo/task
  - status/aprovado
  - area/frontend
  - modulo/estrutura-organizacional
  - execucao/concluida
execucao: concluida
---

# TASK-ORG-006 — Ajustar o aplicativo às decisões de Estrutura Organizacional

## Objetivo

Adequar as telas de Estrutura Organizacional ao envio de foto em duas etapas, à presença multivalorada, ao controle otimista por `ETag`, ao download do relatório e à renomeação de cargos.

## Contexto

Módulo de Estrutura Organizacional, aplicativo React Native. Quatro decisões aprovadas em 2026-09-23 incidem sobre as mesmas telas, e por isso os ajustes ficam em uma única entrega.

As telas foram construídas sobre um mock que divergia do backend pretendido em todos esses pontos: a foto era uma URI local, a presença era valor único, não havia controle de concorrência e o CSV vinha dentro de JSON.

## Escopo

| Origem | Ajuste |
|---|---|
| [ADR-015](../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md) | Enviar a foto em duas etapas e passar `photoFileId` no cadastro; exibir a partir de `photoUrl` |
| [ADR-017](../../02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md) | Exibir `presence` como lista; enviar a lista completa de `sectorIds`; guardar o `ETag` e tratar o HTTP 412 |
| [ADR-018](../../02-arquitetura/adrs/ADR-018-exportacao-csv-direta-localizada.md) | Baixar o relatório com o cabeçalho `Authorization` e entregar o arquivo a partir da resposta |
| [ADR-020](../../02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md) | Consumir `/job-titles` e renomear `role` para `jobTitle` nas telas |

## Fora do escopo

- Implementação no backend, tratada nas tasks `TASK-ORG-001` a `TASK-ORG-005`;
- migração para `camelCase` e `/api/v1`, tratada na [TASK-AUTH-024](task-auth-024-acompanhar-migracao-no-aplicativo.md);
- desenho das telas, que não é alterado por estas decisões.

## Regras e referências

- Os quatro ADRs citados no escopo, todos com `status: aprovado`;
- [Fluxos principais do usuário de Estrutura Organizacional](../../05-experiencia-do-usuario/userflows/fluxos-principais-do-usuario-estrutura-organizacional.md);
- [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml), atualizado pela [TASK-DOC-022](../documentacao/task-doc-022-atualizar-contrato-estrutura-organizacional.md).

## Requisitos técnicos

- A URL de leitura da foto vale 15 minutos e não deve ser cacheada além disso;
- ao receber HTTP 412, o aplicativo recarrega a propriedade e apresenta ao usuário o que mudou, antes de tentar de novo;
- a substituição de setores envia sempre o conjunto completo, e não a diferença;
- o download do relatório não usa navegação direta do navegador.

## Critérios de aceite

- [x] O cadastro de propriedade envia a foto ao Serviço de Arquivos antes de salvar e passa `photoFileId`.
- [x] A foto exibida vem de `photoUrl`, e não de URI local.
- [x] Uma propriedade sem foto é exibida sem erro.
- [x] A presença do setor é exibida como lista, e um setor sem vínculo aparece com lista vazia.
- [x] A edição de setores envia a lista completa de `sectorIds`.
- [x] O aplicativo guarda o `ETag` da leitura e o envia em `If-Match`.
- [x] Ao receber HTTP 412, o aplicativo recarrega a propriedade e não sobrescreve a alteração de outra pessoa.
- [x] O relatório é baixado com o cabeçalho `Authorization` e salvo a partir da resposta, sem token em URL.
- [x] O arquivo salvo abre no Excel em português com colunas e acentos corretos.
- [x] O aplicativo consome o catálogo de cargos em `/job-titles`, e nenhuma referência a `role` permanece no contexto de cargo.

## Pendências

- **Registro — entrega.** O código está no [SURA-Team/sura-app#35](https://github.com/SURA-Team/sura-app/pull/35), empilhado sobre o [SURA-Team/sura-app#32](https://github.com/SURA-Team/sura-app/pull/32) (TASK-ORG-012), que entregou os critérios de foto e de controle otimista da propriedade. Evidências dos critérios marcados:
  - critérios 1 a 3: entregues pelo #32. A foto vai ao Serviço de Arquivos em `src/services/files/files-service.api.js` e volta como `photoFileId`; a tela a exibe a partir de `photoUrl` (`src/features/properties/property-images.js`), sem cache, porque a URL vale 15 minutos (ADR-015, ajuste do #35); os testes `files-service.api.test.js`, `properties-service.mock.test.js`, `property-form-model.test.js` e `property-photo-cache.test.js` cobrem o envio, a exibição e a propriedade sem foto;
  - critério 4: a presença aparece como "Hotéis", "Sedes" ou "Hotéis e sedes", e a lista vazia como "Não vinculado a hotéis nem a sedes" (`src/features/sectors/sector-presentation.js`; testes `sector-presentation.test.js`, `sector-card.test.js` e `sectors-service.test.js`);
  - critério 5: `replacePropertyTypeSectors` envia a lista completa de `sectorIds` com `If-Match` em `PUT /property-types/{type}/sectors` (`src/services/sectors/sectors-service.api.js`; teste `sectors-service.api.test.js`), pela tela dos setores do tipo (PROP 06.1 a 06.4, `src/app/properties/types/[type]/sectors.jsx`; teste `property-type-sectors-model.test.js`). Verificado por Eduardo Kipper em 2026-10-20, no modo mock: o salvar com o aviso de alcance, o bloqueio da retirada com a lista das propriedades e a seleção vazia, que não é enviada;
  - critérios 6 e 7: `withEtag` em `src/services/http/client.js` guarda o `ETag`, e a edição e a inativação da propriedade o enviam em `If-Match`; com HTTP 412, a tela recarrega e mostra "Ver alterações", sem repetir o envio (#32). A tela dos setores do tipo segue o mesmo tratamento: o conflito foi verificado por Eduardo Kipper em 2026-10-20, no modo mock;
  - critério 8: o relatório é pedido com `responseType: "file"`, com o cabeçalho `Authorization` e sem token na URL, e é entregue a partir dos bytes recebidos (`src/services/files/deliver-file.js` e `deliver-file.web.js`); testes `http-client-file.test.js`, `sectors-service.api.test.js` e `deliver-file.test.js`;
  - critério 9: verificado por Eduardo Kipper em 2026-10-20, com o CSV baixado na web, em modo mock, e aberto por duplo clique no Excel em português, com as seis colunas e os acentos corretos;
  - critério 10: `listJobTitles` consome `GET /job-titles` (`src/services/job-titles/`; teste `job-titles-service.test.js`), e o `AppHeader` deixou de ler `user.role` como cargo. O `role` de autorização não foi alterado.

> **Registro — critério alterado.** Por decisão de Eduardo Kipper em 2026-10-20, o critério "As telas consomem `/job-titles` e nenhuma referência a `role` permanece no contexto de cargo" passou a "O aplicativo consome o catálogo de cargos em `/job-titles`, e nenhuma referência a `role` permanece no contexto de cargo". O aplicativo não tem tela de cargos: o catálogo, o cadastro de setor e o vínculo de cargos ao setor são da [TASK-ORG-013](task-org-013-telas-de-setores-e-cargos.md), que passa a ser quem consome o serviço em tela.

> **Registro — tela provisória dos setores do tipo.** Por decisão de Eduardo Kipper em 2026-10-20, a tela dos setores do tipo de propriedade é aberta pelo detalhe da propriedade ("Alterar setores do tipo"). A [Especificação de UX/UI de Estrutura Organizacional](../../05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md), na seção 5.6, ainda não define o lugar da tela na navegação e a leva ao menu Vínculos, tratado na [TASK-DOC-043](../documentacao/task-doc-043-documentar-o-menu-de-vinculos.md) (docs-sura#92, ainda sem merge).

> **Registro — critérios verificados contra o mock de cliente.** Por decisão de Eduardo Kipper em 2026-10-20, um critério sobre o comportamento do aplicativo é marcado quando verificado contra o mock de cliente e por testes. O limite 3 do [ADR-021](../../02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md), "o mock não satisfaz critério de aceite sozinho", trata do mock de dependência, e não do mock de cliente. A mesma regra vale para a [TASK-ORG-012](task-org-012-telas-de-propriedades.md).

> **PENDENTE:** validação contra o backend. O `org-api` não implementa `GET /sectors/report` nem `GET /sectors/presence-ranking` em nenhuma branch, e os critérios 4, 5, 8 e 9 foram verificados contra o mock de cliente e por testes. A permissão do mock é `structures.propertyTypes.sectors.update`, renomeada pela TASK-DOC-045 (docs-sura#126, ainda sem merge) para `structures.propertyTypeSectors.update`.

---

**Área:** [Frontend](../../00-governanca/areas/area-frontend.md) · **Módulo:** [Estrutura Organizacional](../../00-governanca/areas/modulo-estrutura-organizacional.md)
