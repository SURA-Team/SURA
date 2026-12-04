# Especificação da funcionalidade: Token de serviço nas rotas internas da Auth API

**Branch da spec**: `docs/SPEC-004-token-de-servico`

**Tarefa no Suricato**: SPEC-004

**Criada em**: 2026-11-23

**Entrada**: descrição de quem pediu: "Token de serviço nas rotas internas da Auth API. Use o número 004 e o nome curto `token-de-servico` (pasta specs/004-token-de-servico/). Use como base as Tasks TASK-AUTH-044 (docs/09-tasks/), a referência ADR-031 e as decisões já registradas no acervo. Descreva só o que ainda falta fazer, sem repetir o que já está entregue."

## Referências do acervo

- [ADR-031 — Autenticação entre serviços e exposição das rotas internas](../../docs/02-arquitetura/adrs/ADR-031-autenticacao-entre-servicos-e-rotas-internas.md): define o token de serviço, a chave de assinatura própria, os cabeçalhos, a lista de serviços autorizados por rota (`x-sura-consumidor`), as respostas de erro e a exposição por ambiente. Esta spec só trata da parte que cabe à Auth API.
- [ADR-005 — Ciclo de vida dos tokens e sessões](../../docs/02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md): JWK Set, escolha da chave pelo `kid` e regra de rotação.
- [ADR-019 — Respostas e erros de autorização](../../docs/02-arquitetura/adrs/ADR-019-respostas-autorizacao.md): `AUTH_ACCESS_TOKEN_FAILED` e `FORBIDDEN`.
- [ADR-022 — Ambiente de desenvolvimento local](../../docs/02-arquitetura/adrs/ADR-022-ambiente-de-desenvolvimento-local.md): dispensa do token em `local`.
- [Contrato OpenAPI de Autenticação e Acessos](../../docs/04-contratos/openapi/autenticacao-e-acessos.openapi.yaml): operações `getJwks`, `invalidateAuthorizationCache`, `revokeUserSessions`, `issueTemporaryPassword` e `revokeTemporaryPassword`.
- [README dos contratos OpenAPI](../../docs/04-contratos/openapi/README.md), seção "Responsabilidades entre serviços".
- [TASK-USER-034](../../docs/09-tasks/backend/task-user-034-autenticacao-entre-servicos-e-rotas-internas.md): já entregou o verificador do token de serviço no `sura-common` e a proteção das rotas internas do `users-api` e do `files-api`. Esses itens estão fora desta spec, que desbloqueia os critérios 2 e 3 dela.
- [TASK-AUTH-018](../../docs/09-tasks/backend/task-auth-018-resolucao-de-permissoes-com-cache-e-fail-closed.md): regra de negócio de `invalidateAuthorizationCache`, fora desta spec.
- [TASK-INFRA-005](../../docs/09-tasks/infraestrutura/task-infra-005-contratar-o-provedor-de-nuvem-e-configurar-as-contas.md): conta no provedor de nuvem e segredos no gerenciador de segredos, fora desta spec.
- Decisão de 2026-11-18 (`SURA-Team/docs-sura#261`): `getJwks` continua sem token de serviço, para não criar dependência circular com o verificador.

## Esclarecimentos

### Sessão 2026-11-27

- P: Quando um serviço pede o token, a Auth API deve conferir se ele pode chamar aquele destino, ou só se o destino existe? → R: Só confere que o destino (`aud`) é um serviço cadastrado; quem confere se o chamador pode chamar é o destino, pelo `x-sura-consumidor`, como no ADR-031. Destino não cadastrado é recusado com HTTP 400 `VALIDATION_ERROR`.
- P: Quando a Auth API recusa a emissão do token (segredo errado ou serviço não cadastrado), que status HTTP e que código de erro ela devolve? → R: HTTP 401 com o código novo `AUTH_SERVICE_TOKEN_FAILED`, igual para os dois casos, com revisão do catálogo do ADR-019. Não reaproveita `AUTH_ACCESS_TOKEN_FAILED`, que manda o chamador renovar o token, nem `AUTH_LOGIN_FAILED`, que é do login de pessoas.
- P: Como um serviço entra no cadastro da Auth API, e como o segredo dele é trocado sem derrubar as chamadas internas? → R: Cadastro fixo na configuração da Auth API, alterado só por implantação e sem rota de cadastro; a Auth API guarda só o hash de cada segredo, cujo valor fica no gerenciador de segredos do serviço chamador; na troca, cada serviço tem até dois segredos válidos ao mesmo tempo, e o antigo é retirado depois que o novo estiver em uso. No contrato, o cadastro é a lista dos identificadores aceitos na emissão.
- P: As emissões do token de serviço devem gerar evento de auditoria, além do log estruturado? → R: Só as recusas da emissão (`AUTH_SERVICE_TOKEN_FAILED`) geram evento de auditoria (ADR-008), com o identificador informado e a origem, sem o segredo; as emissões aceitas ficam só no log estruturado.

**O que já existe e não é refeito aqui:** o `ServiceTokenVerifier` do `sura-common` (exige `iss` igual ao do access token, `sub` com o serviço chamador, `aud` do serviço de destino e `tokenUse: service`); o JWK Set de `getJwks`, que já publica a chave do access token; a proteção das rotas internas do `users-api` e do `files-api`.

**O que falta (escopo desta spec):** hoje a Auth API não emite token de serviço, e suas quatro rotas internas respondem como rota inexistente (HTTP 404) fora de `local` e `test`. Falta emitir o token, publicar a chave de serviço e passar a exigir o token nessas rotas.

**Telas:** esta funcionalidade não tem tela nem fluxo de usuário final. Os estados de tela da constituição (princípio VII) e o frame do Figma não se aplicam; os "usuários" são os serviços do SURA.

## Cenários de usuário e testes *(obrigatório)*

### História de usuário 1 - Serviço obtém o token de serviço (Prioridade: P1)

Um serviço do SURA (por exemplo, o Serviço de Usuários) precisa chamar a rota interna de outro serviço. Ele apresenta à Auth API o seu identificador e o seu segredo, informa o serviço de destino e recebe um token de serviço curto, que o destino aceita.

**Por que esta prioridade**: sem a emissão, nenhum serviço consegue a credencial que o `users-api` e o `files-api` já exigem. É o que destrava as chamadas internas fora de `local` e `test`, inclusive o vínculo das fotos.

**Teste independente**: pedir o token com um serviço cadastrado e conferir as claims, a validade e o `kid` publicado em `getJwks`; entregar o token ao verificador do `sura-common` e ver que ele é aceito.

**Cenários de aceite**:

1. **Dado** um serviço cadastrado, **quando** ele pede o token de serviço com o segredo correto e um serviço de destino, **então** recebe um token com `iss` igual ao do access token, `sub` com o seu identificador (o mesmo de `x-sura-consumidor`), `aud` do destino, `tokenUse: service` e validade de 15 minutos.
2. **Dado** o token emitido, **quando** o serviço de destino o valida pelo JWK Set, **então** a chave é escolhida por um `kid` publicado em `getJwks` e diferente do `kid` do access token, e o `ServiceTokenVerifier` do `sura-common` aceita o token.
3. **Dado** um serviço com segredo incorreto ou não cadastrado, **quando** pede o token de serviço, **então** a emissão é recusada com HTTP 401 `AUTH_SERVICE_TOKEN_FAILED`, com a mesma resposta nos dois casos, sem revelar se o serviço existe, e a recusa é registrada na auditoria com o identificador informado e a origem, sem o segredo.
4. **Dado** um serviço cadastrado com o segredo correto, **quando** pede o token para um serviço de destino que não está cadastrado, **então** a emissão é recusada com HTTP 400 `VALIDATION_ERROR`.

---

### História de usuário 2 - Rotas internas da Auth API exigem o token de serviço (Prioridade: P1)

As quatro rotas internas da Auth API (`invalidateAuthorizationCache`, `revokeUserSessions`, `issueTemporaryPassword` e `revokeTemporaryPassword`) deixam de responder como inexistentes fora de `local` e `test` e passam a aceitar só chamadas com token de serviço válido, de um serviço listado em `x-sura-consumidor` da operação.

**Por que esta prioridade**: é o objetivo do ADR-031 para a Auth API. Hoje essas operações ficam inacessíveis em desenvolvimento (na nuvem), homologação e produção.

**Teste independente**: com `SURA_ENV` fora de `local` e `test`, chamar cada rota sem token, com token inválido e com token válido de serviço autorizado e de serviço não autorizado, e conferir as respostas.

**Cenários de aceite**:

1. **Dado** `SURA_ENV` fora de `local` e `test`, **quando** uma rota interna recebe chamada sem token de serviço, com token inválido, expirado, com `aud` de outro serviço ou sem `tokenUse: service` (um access token de usuário, por exemplo), **então** responde HTTP 401 `AUTH_ACCESS_TOKEN_FAILED`, e não mais HTTP 404.
2. **Dado** `SURA_ENV` fora de `local` e `test`, **quando** uma rota interna recebe token de serviço válido de um serviço listado em `x-sura-consumidor` da operação, **então** responde normalmente.
3. **Dado** `SURA_ENV` fora de `local` e `test`, **quando** uma rota interna recebe token de serviço válido de um serviço que não está em `x-sura-consumidor` da operação, **então** responde HTTP 403 `FORBIDDEN`.
4. **Dado** `SURA_ENV` igual a `local` ou `test`, **quando** uma rota interna recebe chamada sem token, **então** responde normalmente, por configuração.
5. **Dado** o contrato e a implementação, **quando** o teste de contrato compara a lista de serviços aceita em cada rota interna com `x-sura-consumidor`, **então** as listas são iguais.

---

### História de usuário 3 - Rotação da chave de serviço e troca de segredo (Prioridade: P2)

Quem opera a Auth API precisa girar ou revogar o par de chaves de serviço sem afetar o login dos usuários, e trocar o segredo de um serviço sem interromper as chamadas internas dele.

**Por que esta prioridade**: é consequência da chave própria exigida pelo ADR-031, mas a primeira entrega funciona com um par de chaves.

**Teste independente**: publicar um par novo e conferir que o JWK Set traz as duas chaves públicas de serviço até que todo token assinado com a anterior expire, e que o access token continua válido durante e depois da rotação.

**Cenários de aceite**:

1. **Dado** um par de chaves de serviço em uso, **quando** um par novo é publicado, **então** as duas chaves públicas valem até que todo token assinado com a anterior tenha expirado, conforme o ADR-005.
2. **Dado** a rotação ou revogação da chave de serviço, **quando** um usuário usa o access token, **então** nada muda para ele.
3. **Dado** um serviço com dois segredos válidos durante a troca, **quando** pede o token com qualquer um dos dois, **então** recebe o token; **e quando** o segredo antigo é retirado do cadastro, **então** o pedido com ele é recusado com HTTP 401 `AUTH_SERVICE_TOKEN_FAILED`.

---

### Casos de borda

- O serviço pede token para um destino que não está cadastrado: a emissão é recusada com HTTP 400 `VALIDATION_ERROR` (FR-007).
- O serviço pede token para um destino cadastrado que ele não pode chamar: a emissão acontece, e o destino recusa a chamada com HTTP 403 `FORBIDDEN`, por não encontrar o chamador em `x-sura-consumidor` (cenário 2.3).
- Token de serviço expirado durante uma chamada: a rota interna responde HTTP 401 `AUTH_ACCESS_TOKEN_FAILED`, e o chamador renova o token.
- `getJwks` continua acessível sem token de serviço, pela decisão de 2026-11-18.
- Access token de usuário com `aud` correto apresentado como token de serviço: recusado, por falta de `tokenUse: service`.
- Auth API indisponível por mais de 15 minutos: as chamadas internas fora de `local` e `test` são interrompidas, custo já aceito no ADR-031.
- O contrato marca `invalidateAuthorizationCache` como `APROVADO_NAO_IMPLEMENTADO` e traz o `x-sura-consumidor` dela como texto, enquanto as outras três trazem lista: o contrato deve ficar uniforme (lista) para a comparação do cenário 2.5 funcionar.

## Requisitos *(obrigatório)*

### Requisitos funcionais

- **FR-001**: A Auth API DEVE emitir token de serviço pelo fluxo de *client credentials*, a partir do identificador e do segredo do serviço chamador e do serviço de destino informado.
- **FR-002**: O token DEVE trazer `iss` igual ao do access token, `sub` com o identificador do serviço chamador (o mesmo de `x-sura-consumidor`), `aud` do serviço de destino, `tokenUse: service` e validade de 15 minutos.
- **FR-003**: O token de serviço DEVE ser assinado com um par de chaves próprio, diferente do par do access token, e a chave pública DEVE ser publicada no mesmo JWK Set de `getJwks`, com `kid` diferente.
- **FR-004**: A rotação do par de chaves de serviço DEVE seguir a regra do ADR-005, e girar ou revogar a chave de serviço NÃO DEVE afetar o access token nem o login.
- **FR-005**: As quatro rotas internas da Auth API DEVEM exigir o token de serviço em `Authorization`, conferido pelo `ServiceTokenVerifier` do `sura-common`, e NÃO DEVEM mais responder HTTP 404 para esconder a rota.
- **FR-006**: Cada rota interna DEVE aceitar só os serviços listados em `x-sura-consumidor` da operação no contrato, que é a única fonte da lista.
- **FR-007**: A Auth API DEVE emitir o token só quando o serviço de destino informado é um serviço cadastrado, e DEVE recusar com HTTP 400 `VALIDATION_ERROR` o destino não cadastrado. A emissão NÃO DEVE conferir se o chamador pode chamar o destino: essa conferência é do serviço de destino, pelo `x-sura-consumidor` (FR-006), e a Auth API não guarda as políticas dos outros serviços (ADR-031, alternativa "Escopos na Auth API").
- **FR-008**: O token de serviço DEVE ser dispensado só quando o ambiente é `local` ou `test`, por configuração; desenvolvimento (na nuvem), homologação e produção o exigem.
- **FR-009**: Nas rotas internas, as respostas de erro DEVEM ser HTTP 401 `AUTH_ACCESS_TOKEN_FAILED` para token ausente, inválido, expirado ou com `aud` de outro serviço, e HTTP 403 `FORBIDDEN` para serviço fora de `x-sura-consumidor`, sem código novo no catálogo. O código novo da emissão do token fica no FR-010.
- **FR-010**: A recusa da emissão por segredo incorreto ou serviço não cadastrado DEVE responder HTTP 401 com o código `AUTH_SERVICE_TOKEN_FAILED`, com a mesma resposta nos dois casos, para não revelar se o serviço existe. O código é novo no catálogo da classe Autenticação do ADR-019, que DEVE ser revisto no PR da spec, e é diferente de `AUTH_ACCESS_TOKEN_FAILED` porque a recusa é erro de configuração do chamador, que não deve repetir o pedido.
- **FR-011**: A Auth API DEVE manter o cadastro dos serviços na própria configuração, alterado só por implantação, sem rota de cadastro. A Auth API DEVE guardar só o hash de cada segredo, e NÃO DEVE guardar o segredo em texto claro; o valor do segredo fica no gerenciador de segredos do serviço chamador (ADR-031). Para a troca do segredo, cada serviço DEVE poder ter até dois segredos válidos ao mesmo tempo, e o segredo antigo, depois de retirado do cadastro, DEVE ser recusado como segredo incorreto (FR-010).
- **FR-012**: Segredos, chaves privadas e o token completo NÃO DEVEM aparecer em logs nem em respostas; os logs estruturados DEVEM registrar o serviço chamador e o motivo da recusa, com o identificador de correlação.
- **FR-013**: As quatro rotas internas NÃO DEVEM ler `X-Forwarded-Authorization`, porque a conferência de permissão do usuário é feita antes pelo Serviço de Usuários.
- **FR-014**: `getJwks` DEVE continuar sem token de serviço e fora do gateway de API; nenhuma rota interna é exposta no gateway de API.
- **FR-015**: O contrato OpenAPI de Autenticação e Acessos DEVE descrever a operação de emissão do token e o cadastro dos serviços, como a lista dos identificadores de serviço aceitos na emissão, e DEVE ser alterado na branch da spec, junto com o `plan.md`, antes do código (constituição, princípio II; ADR-039, item 3).
- **FR-016**: Cada recusa da emissão com `AUTH_SERVICE_TOKEN_FAILED` DEVE gerar um evento de auditoria, conforme o ADR-008, com o identificador de serviço informado, a origem e o identificador de correlação, sem o segredo. As emissões aceitas NÃO DEVEM gerar evento de auditoria e ficam só no log estruturado (FR-012).

### Entidades principais

- **Serviço cadastrado**: serviço do SURA com identificador (o mesmo de `x-sura-consumidor`) e até dois segredos válidos, dos quais a Auth API guarda só o hash; autorizado a pedir token de serviço e aceito como destino (`aud`). O cadastro muda só por implantação da Auth API.
- **Token de serviço**: credencial curta (15 minutos) que identifica o serviço chamador e o serviço de destino.
- **Par de chaves de serviço**: chave de assinatura própria do token de serviço, com `kid` publicado no JWK Set, separada da chave do access token.

## Critérios de sucesso *(obrigatório)*

### Resultados mensuráveis

- **SC-001**: 100% das chamadas às rotas internas da Auth API sem token de serviço válido, fora de `local` e `test`, são recusadas com 401 ou 403, e nenhuma responde 404.
- **SC-002**: Um serviço cadastrado obtém o token e é aceito pelo verificador do `sura-common`, em todos os ambientes que exigem o token.
- **SC-003**: Nenhum token de serviço é aceito por serviço de destino diferente do `aud`, e nenhum access token de usuário é aceito como token de serviço.
- **SC-004**: A lista de serviços aceita por cada rota interna é igual à de `x-sura-consumidor` no contrato, conferida por teste automatizado.
- **SC-005**: Uma rotação da chave de serviço não invalida nenhum access token nem exige novo login de usuário.
- **SC-006**: Nenhum segredo, chave privada ou token completo aparece nos logs e nas respostas, conferido por teste.

## Premissas

- A validade de 15 minutos, a chave própria no mesmo JWK Set, os cabeçalhos e as respostas de erro já estão decididos no ADR-031 e não são rediscutidos aqui.
- O envio do token pelos serviços chamadores (inclusive quando o chamador é o `auth-api`) e a proteção do `users-api` e do `files-api` ficam na TASK-USER-034.
- O desenvolvimento em `local` e `test` não depende da conta no provedor de nuvem; a implantação fora deles depende da TASK-INFRA-005 para os segredos no gerenciador de segredos.
- A regra de negócio de `invalidateAuthorizationCache` fica na TASK-AUTH-018; aqui entra só a proteção da rota.
- A decisão é de mão única por tocar autenticação: a revisão do ADR-031 e do ADR-019 e a alteração do contrato entram nesta branch, junto com o `plan.md` e antes do código, e recebem merge no mesmo PR da spec (ADR-039, item 3).
- A auditoria da emissão está decidida no FR-016. O limite de requisições na emissão do token não foi decidido no acervo e fica para o plano, se necessário.
