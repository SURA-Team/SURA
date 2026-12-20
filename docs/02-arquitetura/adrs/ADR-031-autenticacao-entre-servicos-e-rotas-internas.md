---
tipo: adr
status: aprovado
identificador: ADR-031
decisao: aceito
area: arquitetura
atualizado_em: 2026-12-16
tags:
  - tipo/adr
  - status/aprovado
  - decisao/aceito
  - area/arquitetura
---

# ADR-031 — Autenticação entre serviços e exposição das rotas internas

| Campo | Valor |
|---|---|
| Status | Aceito |
| Data | 2026-11-10 |
| Decisores | Tech Lead (decisões de 2026-11-06 e 2026-11-10); executor da TASK-DOC-074 (nome do cabeçalho do token do usuário, delegado pelo Tech Lead em 2026-11-10); Eduardo Kipper (emissão e cadastro, em 2026-11-27) |
| Revisão | Em 2026-11-27, pela SPEC-004 (`specs/004-token-de-servico/`), acrescenta a seção "Emissão do token e cadastro dos serviços": destino conferido só pelo cadastro, recusa com `AUTH_SERVICE_TOKEN_FAILED`, cadastro fixo na configuração da Auth API, com hash SHA-256 do segredo e até dois segredos válidos na troca, emissão sem limite de requisições e auditoria das recusas. O restante da versão aceita permanece |

## Contexto

Os serviços do SURA chamam operações de consumo interno uns dos outros. Pela decisão do Tech Lead de 2026-10-06, registrada no [README dos contratos OpenAPI](../../04-contratos/openapi/README.md) (status: em revisão), seção "Responsabilidades entre serviços", essas operações ficam no contrato do serviço que as fornece, com a tag `Interno` e a extensão `x-sura-consumidor`, que lista os serviços que as consomem. Hoje elas são:

| Serviço que fornece | Operações internas |
| --- | --- |
| Autenticação e Acessos | `invalidateAuthorizationCache`, `revokeUserSessions`, `issueTemporaryPassword` e `revokeTemporaryPassword` |
| Usuários | `listPropertyUserLinks`, `countPropertyUserLinks`, `countSectorUserLinks`, `listPropertyJobTitles`, `listPropertyManagerCandidates`, `lookupUsersByIds` (TASK-DOC-084), `findUserIdentityByEmail`, `getUserIdentity`, `getUserAuthorization` e `registerPermissionCatalog` |
| Estrutura Organizacional | `getJobTitleAncestors`, `checkUserPropertyManagerChange` e `applyUserPropertyManagerChange` (SPEC-013) |
| Arquivos | `issueFileReadUrl`, `linkFile` e `unlinkFile` |

O mesmo README registra que a autenticação do serviço chamador "depende de ADR próprio ainda não criado". Até este ADR:

- as rotas internas do `users-api` não exigem credencial do serviço chamador, e por isso não são expostas no gateway de API;
- as rotas internas do `files-api` e as do `auth-api` respondem como rota inexistente (HTTP 404) fora dos ambientes `local` e `test`. Por isso, a foto da propriedade e a foto de perfil, que dependem do vínculo do arquivo ([ADR-015 — Fotos pelo Serviço de Arquivos](ADR-015-fotos-pelo-servico-de-arquivos.md)), não funcionam em homologação nem em produção;
- algumas operações internas, como `listPropertyUserLinks`, conferem uma permissão do usuário (`x-sura-permissao`) e recebem o access token do usuário no cabeçalho `Authorization`.

O access token já é assinado em RS256, com a chave pública publicada pela Auth API em um JWK Set e escolhida pelo `kid`, conforme o [ADR-005 — Ciclo de vida dos tokens e sessões](ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md). A [seção 5.4 do HLD geral do SURA](../hld/hld-geral-sura.md#54-comunicação-entre-serviços) define a comunicação entre serviços por REST interno sobre HTTPS, sob `/api/v1` ([ADR-012 — Versionamento em `/api/v1`](ADR-012-versionamento-publico-api-v1.md)). Pelo [ADR-004 — Isolamento dos ambientes na nuvem](ADR-004-isolamento-dos-ambientes-na-nuvem.md), desenvolvimento e homologação dividem a conta de não produção.

A [TASK-DOC-074 — Propor o ADR-031 de autenticação entre serviços e rotas internas](../../09-tasks/documentacao/task-doc-074-propor-o-adr-031-de-autenticacao-entre-servicos.md) levou as perguntas ao Tech Lead antes da escrita. O Tech Lead decidiu o mecanismo e a exposição por ambiente em 2026-11-06 (decisão DOC-074 do Suricato) e as seis lacunas restantes em 2026-11-10 (decisão DEC-002 do Suricato). O nome do cabeçalho do token do usuário foi delegado ao executor da Task e escolhido por ele em 2026-11-10.

## Decisão

### Token de serviço

Um serviço prova sua identidade a outro com um **token de serviço** curto, emitido pela Auth API pelo fluxo de *client credentials*:

- cada serviço tem um segredo próprio, guardado no gerenciador de segredos, que apresenta à Auth API para obter o token;
- o token identifica o serviço chamador. O identificador é o mesmo usado em `x-sura-consumidor`, para que a verificação da rota compare os dois diretamente;
- o `aud` do token é o serviço de destino. Um token emitido para um serviço não é aceito por outro;
- o token vale **15 minutos**, como o access token. O serviço chamador guarda o token em cache e o renova antes de expirar, sem pedir um token novo a cada chamada.

### Emissão do token e cadastro dos serviços

Revisão de 2026-11-27 (SPEC-004):

- **Cadastro.** A Auth API mantém o cadastro dos serviços na própria configuração, alterado só por implantação, sem operação de cadastro. O cadastro é a lista `ServiceIdentifier` do [Contrato OpenAPI de Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml): um serviço novo entra nela no mesmo PR que o cadastra.
- **Segredo.** A Auth API guarda só o hash de cada segredo, nunca o valor; o valor fica no gerenciador de segredos do serviço chamador. Para a troca, cada serviço tem até dois segredos válidos ao mesmo tempo, e o antigo é retirado do cadastro depois que o novo estiver em uso.
- **Hash do segredo.** O segredo é gerado aleatoriamente, com pelo menos 32 bytes, e o hash é SHA-256, comparado em tempo constante, inclusive para serviço não cadastrado. O hash lento do [ADR-006](ADR-006-protecao-e-armazenamento-de-senhas.md) existe para senhas escolhidas por pessoas, que podem ser adivinhadas por tentativa; um segredo aleatório de 256 bits não pode, e o hash lento só custaria CPU a cada emissão. Como desfazer: gerar os hashes no algoritmo novo, trocar o segredo da Auth API e reimplantá-la; os segredos dos chamadores não mudam.
- **Limite de requisições.** A emissão não tem limite de requisições: a rota só é acessível pela rede interna, fora do gateway de API, o segredo não pode ser adivinhado por tentativa, e toda recusa é auditada. Um limite poria o Redis no caminho de toda chamada interna. Como desfazer: acrescentar um limite por origem com o limitador do [ADR-009](ADR-009-redis-para-limite-de-requisicoes-e-cache.md) e `AUTH_RATE_LIMIT_EXCEEDED`, sem mudar dado salvo nem contrato já usado.
- **Destino.** A emissão confere só que o destino (`aud`) é um serviço cadastrado; destino não cadastrado é recusado com HTTP 400 `VALIDATION_ERROR`. Se o chamador pode chamar a operação continua sendo conferido só pelo serviço de destino, pelo `x-sura-consumidor` (seção "Serviços autorizados por rota").
- **Recusa.** Segredo incorreto e serviço não cadastrado recebem a mesma resposta, HTTP 401 `AUTH_SERVICE_TOKEN_FAILED`, código acrescentado ao catálogo do [ADR-019](ADR-019-respostas-autorizacao.md), que não revela se o serviço existe.
- **Auditoria.** Cada recusa da emissão gera um evento de auditoria, conforme o [ADR-008](ADR-008-retencao-e-integridade-da-auditoria.md), com o identificador informado e a origem, sem o segredo. A emissão aceita fica só no log estruturado.

Revisão de 2026-12-15 ([DEC-118](https://suricatotask.lovable.app/decisoes) q1, decisão de Eduardo Kipper; TASK-USER-034):

- **A Auth API como chamadora.** Quando a Auth API chama as rotas internas de outro serviço, como as consultas de identidade e de autorização do Serviço de Usuários no login e na renovação, ela não pede o token a si mesma por *client credentials*: assina o próprio token direto, com a chave de assinatura do token de serviço, com as mesmas claims dos tokens que emite aos outros serviços e o identificador `autenticacao-e-acessos`. Não há segredo nem hash da Auth API no cadastro, e essa assinatura não depende do cadastro dos segredos dos outros serviços. O token é guardado até pouco antes de vencer e descartado depois de um HTTP 401 do destino. Como desfazer: cadastrar um segredo para `autenticacao-e-acessos` e pedir o token pela emissão, como os demais serviços, sem mudar o destino nem o contrato.

### Chave de assinatura

A Auth API assina o token de serviço com um **par de chaves próprio**, diferente do par do access token:

- a chave pública é publicada no **mesmo JWK Set** do access token, com `kid` diferente;
- o serviço de destino escolhe a chave pelo `kid`, como já faz com o access token (ADR-005);
- a rotação segue a regra do ADR-005: o par novo é publicado, e as duas chaves públicas valem até que todo token assinado com a anterior tenha expirado. Com a validade de 15 minutos, a janela de rotação é a mesma do access token;
- a chave de serviço pode girar ou ser revogada sem afetar o login dos usuários.

### Credenciais na chamada

| Cabeçalho | Conteúdo | Obrigatório |
| --- | --- | --- |
| `Authorization` | `Bearer <token de serviço>` | Sim, fora de `local` e `test` |
| `X-Forwarded-Authorization` | `Bearer <access token do usuário>` | Não. Vai quando a ação é feita em nome de um usuário |

- A rota interna autoriza o **serviço**, por isso a credencial dele vai no cabeçalho padrão.
- O token do usuário é opcional porque há chamadas internas sem usuário, como o `registerPermissionCatalog` executado na implantação.
- Quando o cabeçalho do usuário vier, o serviço de destino o valida como qualquer access token (ADR-005). As operações internas que conferem uma permissão do usuário (`x-sura-permissao`) passam a ler o token desse cabeçalho, e não mais de `Authorization`.
- O usuário identificado alimenta a rastreabilidade por usuário e origem (`RNF-AUD-02`, nos [Requisitos não funcionais de Autenticação e Acessos](../requisitos-nao-funcionais/autenticacao-e-acessos.md)).

### Serviços autorizados por rota

- A fonte da lista de serviços autorizados em cada rota interna é a extensão **`x-sura-consumidor`** do contrato OpenAPI.
- O **serviço de destino** faz a verificação: aceita a chamada só quando o serviço identificado no token está na lista da operação.
- Um teste de contrato garante que a lista conferida pela implementação é igual à do contrato.

### Respostas de erro

As rotas internas seguem o [ADR-019 — Respostas e erros de autorização](ADR-019-respostas-autorizacao.md), sem código novo no catálogo:

| Situação | Resposta |
| --- | --- |
| Token de serviço ausente, inválido, expirado ou com `aud` de outro serviço | HTTP 401 `AUTH_ACCESS_TOKEN_FAILED` |
| Token de serviço válido, mas o serviço não está em `x-sura-consumidor` da operação | HTTP 403 `FORBIDDEN` |

A resposta HTTP 404 deixa de ser usada para esconder a rota interna.

### Exposição por ambiente

As rotas internas **nunca** são expostas no gateway de API, em nenhum ambiente.

| Ambiente | Token de serviço | Acesso |
| --- | --- | --- |
| `local` | Não exigido, por configuração | Composição local ([ADR-022](ADR-022-ambiente-de-desenvolvimento-local.md)) |
| `test` | Não exigido, por configuração | Testes automatizados |
| desenvolvimento (nuvem) | Exigido | Fora do gateway de API |
| homologação | Exigido | Só pela rede interna, fora do gateway de API |
| produção | Exigido | Só pela rede interna, fora do gateway de API |

A dispensa do token vale só quando o ambiente é `local` ou `test`. Desenvolvimento exige o token como homologação e produção, para que falhas de autenticação apareçam antes de homologação.

Revisto em 2026-12-04, por decisão de Eduardo Kipper: a decisão passa a ser descrita pela capacidade, e não pelo produto de um provedor de nuvem, conforme o [ADR-044 — Provedor de nuvem em avaliação](ADR-044-provedor-de-nuvem-em-avaliacao.md).

## Consequências

### Positivas

- O vínculo da foto da propriedade e da foto de perfil passa a funcionar fora do ambiente local, porque as rotas internas do `files-api` deixam de responder 404.
- Cada rota interna aceita só os serviços listados no contrato, e a lista tem uma única fonte.
- A verificação reaproveita o JWK Set e a escolha de chave por `kid` do access token.
- A chave de serviço gira ou é revogada sem afetar o login dos usuários.
- Quem chama distingue um token mal configurado (401) de um serviço não autorizado (403).

### Negativas e custos

- A Auth API passa a ser dependência de toda chamada interna fora de `local` e `test`. O cache do token de 15 minutos reduz as chamadas, mas uma indisponibilidade da Auth API maior que a validade do token interrompe as chamadas internas.
- A Auth API precisa de uma operação de emissão do token de serviço e do cadastro dos serviços com seus segredos, a descrever no [Contrato OpenAPI de Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml).
- Cada serviço precisa de um segredo no gerenciador de segredos, o que depende da conta na nuvem da TASK-INFRA-005.
- As operações internas que conferem permissão do usuário mudam o cabeçalho de onde leem o token do usuário. Os serviços chamadores precisam enviar os dois cabeçalhos.
- Os contratos passam a declarar a credencial do serviço chamador nas operações com a tag `Interno`.

### Implementação

A implementação nos serviços fica na [TASK-USER-034 — Proteger as rotas internas com a autenticação entre serviços](../../09-tasks/backend/task-user-034-autenticacao-entre-servicos-e-rotas-internas.md), para o `users-api`, o `files-api` e os serviços chamadores, e na [TASK-AUTH-044 — Emitir o token de serviço e proteger as rotas internas da Auth API](../../09-tasks/backend/task-auth-044-token-de-servico-e-rotas-internas-da-auth-api.md), para a emissão do token de serviço e as rotas internas do `auth-api`. A decisão é de mão única: no Suricato, o código só é liberado depois da confirmação na reunião de sexta.

## Alternativas consideradas

| Questão | Alternativa | Por que não foi escolhida |
| --- | --- | --- |
| Chave de assinatura | A mesma chave do access token, com `aud` próprio | Só o `aud` impediria que um token fosse aceito no lugar do outro, e girar a chave de serviço afetaria o login dos usuários |
| Chave de assinatura | Par próprio publicado em rota separada | Acrescenta configuração em todos os serviços e quase não traz ganho sobre o mesmo JWK Set com `kid` diferente |
| Validade | 60 minutos | Aumenta a janela de rotação do ADR-005 e o tempo de uso de um token vazado |
| Validade | 5 minutos | Multiplica as chamadas à Auth API |
| Credenciais na chamada | Token do usuário em `Authorization` e token de serviço em cabeçalho próprio | A rota interna autoriza o serviço, cuja credencial deve ir no cabeçalho padrão |
| Credenciais na chamada | Token único com o usuário embutido | Obrigaria a Auth API a emitir um token a cada requisição |
| Serviços autorizados | Lista na configuração do serviço de destino | Criaria uma segunda lista, que acabaria divergindo do `x-sura-consumidor` |
| Serviços autorizados | Escopos na Auth API | A Auth API guardaria as políticas dos outros serviços, e cada mudança exigiria uma nova implantação dela |
| Respostas de erro | HTTP 404 em qualquer falha | Protege pouco, porque as rotas internas já ficam fora do gateway de API, e atrapalha o diagnóstico. É o comportamento atual do `files-api` que impede o vínculo das fotos |
| Ambiente de desenvolvimento | Sem exigir o token, como `local` e `test` | As falhas de autenticação só apareceriam em homologação. Desenvolvimento e homologação dividem a mesma conta (ADR-004) |
| Destino na emissão | Conferir o par chamador e destino na Auth API, pelo `x-sura-consumidor` de todos os contratos ou por lista própria | A Auth API passaria a guardar as políticas dos outros serviços, como nos escopos já recusados acima |
| Recusa da emissão | Reaproveitar `AUTH_ACCESS_TOKEN_FAILED` ou `AUTH_LOGIN_FAILED` | O primeiro pede a renovação do token, e o chamador repetiria o pedido sem resolver; o segundo é do login de pessoas e misturaria os dois na auditoria e nas métricas |
| Cadastro dos serviços | Operações de cadastro na Auth API, com permissão e auditoria próprias | Serviço novo é raro e já exige implantação; a operação seria mais uma superfície a proteger |
| Cadastro dos serviços | Um só segredo por serviço | A troca do segredo exigiria implantar a Auth API e o chamador juntos, com chamadas recusadas no intervalo |
| Hash do segredo | bcrypt ou Argon2, como as senhas (ADR-006) | Protegem segredo fraco contra tentativa, o que não se aplica a um segredo aleatório de 256 bits, e custariam centenas de milissegundos de CPU a cada emissão |
| Limite de requisições na emissão | Limite por origem no Redis | Dependência nova no caminho de toda chamada interna, para uma rota que já fica só na rede interna e cujo segredo não pode ser adivinhado |
| Auditoria da emissão | Auditar também as emissões aceitas | Uma emissão a cada 15 minutos por par de serviços é rotina, e o log estruturado basta |

## Referências

- [TASK-DOC-074 — Propor o ADR-031 de autenticação entre serviços e rotas internas](../../09-tasks/documentacao/task-doc-074-propor-o-adr-031-de-autenticacao-entre-servicos.md)
- [TASK-USER-034 — Proteger as rotas internas com a autenticação entre serviços](../../09-tasks/backend/task-user-034-autenticacao-entre-servicos-e-rotas-internas.md)
- [README dos contratos OpenAPI](../../04-contratos/openapi/README.md) (status: em revisão), seção "Responsabilidades entre serviços"
- [HLD geral do SURA](../hld/hld-geral-sura.md), seção 5.4
- [ADR-004 — Isolamento dos ambientes na nuvem](ADR-004-isolamento-dos-ambientes-na-nuvem.md)
- [ADR-005 — Ciclo de vida dos tokens e sessões](ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md)
- [ADR-007 — Modelo de autorização](ADR-007-modelo-de-autorizacao.md)
- [ADR-012 — Versionamento em `/api/v1`](ADR-012-versionamento-publico-api-v1.md)
- [ADR-015 — Fotos pelo Serviço de Arquivos](ADR-015-fotos-pelo-servico-de-arquivos.md)
- [ADR-019 — Respostas e erros de autorização](ADR-019-respostas-autorizacao.md)
- [ADR-021 — Mocks de dependências entre serviços](ADR-021-mocks-de-dependencias-entre-servicos.md)
- [ADR-022 — Ambiente de desenvolvimento local](ADR-022-ambiente-de-desenvolvimento-local.md)
- Decisões DOC-074 (2026-11-06) e DEC-002 (2026-11-10) na aba Decisões do Suricato
