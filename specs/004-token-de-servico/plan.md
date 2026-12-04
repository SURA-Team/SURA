# Plano de implementação: Token de serviço nas rotas internas da Auth API

**Branch da spec**: `docs/SPEC-004-token-de-servico` | **Data**: 2026-11-27 | **Spec**: [spec.md](spec.md)

**Entrada**: especificação da funcionalidade em `specs/004-token-de-servico/spec.md`

**Observação**: este arquivo é do Tech Lead (ADR-039, item 4): as decisões técnicas da funcionalidade ficam aqui. Uma dúvida do dev durante a implementação indica que o plano precisa de ajuste.

## Resumo

A Auth API passa a emitir o token de serviço do ADR-031 pelo fluxo de *client credentials* (`issueServiceToken`), assinado com um par de chaves próprio publicado no mesmo JWK Set de `getJwks`. As quatro rotas internas dela (`invalidateAuthorizationCache`, `revokeUserSessions`, `issueTemporaryPassword` e `revokeTemporaryPassword`) deixam de responder HTTP 404 fora de `local` e `test` e passam a exigir o token, conferido pelo `ServiceTokenVerifier` do `sura-common`, com a lista de `x-sura-consumidor`.

A abordagem reaproveita o que já existe: a carga e a rotação de chaves do access token (`application/signing_keys.py`) montam um segundo conjunto de chaves, e a proteção das rotas internas copia o desenho do `files-api` e do `users-api` (TASK-USER-034). O cadastro dos serviços é uma constante do código, igual ao enum `ServiceIdentifier` do contrato, com os hashes SHA-256 dos segredos lidos do gerenciador de segredos ou de arquivo não versionado. Não há tabela nova. As decisões e as alternativas estão na [pesquisa](research.md).

## Contexto técnico

**Linguagem e versão**: Python 3.12

**Dependências principais**: FastAPI, `cryptography` (já usada para o RS256 do access token), `sura-common` (`ServiceTokenVerifier`, envelopes, logs). Nenhuma dependência nova.

**Armazenamento**: nenhum novo. Cadastro e hashes na configuração da Auth API, chaves no gerenciador de segredos ou em arquivo não versionado (ADR-022), auditoria no destino atual do `auth-api` (ADR-008). Sem migração.

**Testes**: pytest em `services/auth-api/tests/unit` e `tests/contract`. Não há teste de integração: a funcionalidade não usa banco nem integração externa nova, e a verificação ponta a ponta (token emitido aceito pelo `ServiceTokenVerifier` com o JWK Set servido por `getJwks`) roda no teste de contrato, pelo cliente HTTP de teste.

**Plataforma alvo**: serviço `auth-api` em contêineres gerenciados (ADR-002).

**Partes afetadas**: `services/auth-api`; `.env.example` da raiz; `docs/04-contratos/openapi/autenticacao-e-acessos.openapi.yaml`; ADR-031 e ADR-019. O `sura-common` não muda.

**Impacto no ambiente de quem desenvolve**: com `SURA_ENV=development`, o padrão do `.env.example` para rodar o `auth-api` fora do Docker, a chave do token de serviço passa a ser obrigatória, como já é a do access token (pesquisa, R2). Quem usa esse modo precisa gerar um segundo PEM e apontar `SERVICE_TOKEN_PRIVATE_KEY_FILE`. No Compose, com `SURA_ENV=local`, nada muda.

**Metas de desempenho**: a spec não define meta. A emissão é só leitura de configuração em memória, um SHA-256 e uma assinatura RSA, sem I/O, e as rotas internas ganham só a verificação da assinatura.

**Restrições**: segredo, hash, chave privada e token completo nunca em log, auditoria ou resposta (FR-012, princípio IV); resposta da recusa igual para segredo errado e serviço não cadastrado, inclusive no tempo de resposta (FR-010).

**Escala e escopo**: quatro serviços cadastrados, até dois segredos por serviço, uma emissão a cada 15 minutos por par de serviços.

## Verificação da constituição

*Conferida antes da Fase 0 e de novo depois do desenho da Fase 1. Sem violação.*

| Princípio | Situação | Como o plano atende |
| --- | --- | --- |
| I. Spec primeiro | Atende | `spec.md` esclarecido; este plano, o contrato e as revisões de ADR entram na mesma branch antes do código |
| II. Contrato primeiro | Atende | Contrato de Autenticação e Acessos alterado nesta branch: `issueServiceToken`, `serviceToken`, `ServiceIdentifier` e respostas 401 e 403 das rotas internas. Segue ADR-010, ADR-011, ADR-012 e ADR-019. Nenhuma rota ou campo usado por outro serviço é removido: as rotas internas só passam a exigir o token previsto no ADR-031 |
| III. Dados por serviço | Atende | Sem banco novo e sem acesso a banco de outro serviço. O `sura-common` não recebe regra de negócio |
| IV. Segurança e LGPD | Atende | Decisões de autenticação registradas na revisão do ADR-031 e do ADR-019 nesta branch, inclusive o hash SHA-256 do segredo, a emissão sem limite de requisições e o 403 de serviço sem `requiredPermission`. Segredo só como hash, chaves no gerenciador de segredos em `production`, nada sensível em log ou resposta, recusa sem revelar se o serviço existe |
| V. Auditoria e logs | Atende | Evento `serviceTokenDenied` (ADR-008); logs JSON com correlação, sem segredo |
| VI. Testes em camadas | Atende | Unitários (emissão, cadastro, chaves, auditoria) e de contrato (emissão, rotas internas, `x-sura-consumidor`, `ServiceIdentifier`, `getJwks` e o verificador do `sura-common` contra o JWK Set servido). Sem banco nem integração externa nova, não há teste de integração a escrever |
| VII. Telas e estados | Não se aplica | Sem tela |
| VIII. Clientes sem regra | Não se aplica | Sem cliente |
| IX. Simplicidade | Atende | Nenhum serviço, dependência ou infraestrutura nova; sem Redis na emissão (pesquisa, R6). A unificação da proteção interna dos três serviços no `sura-common` fica fora, por ser reorganização estrutural |

## Contratos e decisões do acervo

- **Contratos**: [Contrato OpenAPI de Autenticação e Acessos](../../docs/04-contratos/openapi/autenticacao-e-acessos.openapi.yaml). O resumo das mudanças está em [contracts/README.md](contracts/README.md).
- **ADRs alterados nesta branch** (decisões de mão única, por tocarem autenticação):
  - [ADR-031 — Autenticação entre serviços e exposição das rotas internas](../../docs/02-arquitetura/adrs/ADR-031-autenticacao-entre-servicos-e-rotas-internas.md): nova seção "Emissão do token e cadastro dos serviços" e novas alternativas;
  - [ADR-019 — Respostas e erros de autorização](../../docs/02-arquitetura/adrs/ADR-019-respostas-autorizacao.md): `AUTH_SERVICE_TOKEN_FAILED` (401) no catálogo.
- **ADRs seguidos**: ADR-005 (chaves, `kid` e rotação), ADR-008 (auditoria), ADR-010, ADR-011, ADR-012, ADR-021 (mocks), ADR-022 (ambiente local).

## Estrutura do projeto

### Documentação (desta funcionalidade)

```text
specs/004-token-de-servico/
├── spec.md
├── plan.md              # Este arquivo
├── research.md          # Fase 0
├── data-model.md        # Fase 1
├── quickstart.md        # Fase 1
├── contracts/README.md  # Fase 1; o oficial fica em docs/04-contratos/
├── checklists/requirements.md
└── tasks.md             # Fase 2 (/speckit-tasks)
```

### Código-fonte (raiz do repositório)

```text
services/auth-api/
├── src/auth_api/
│   ├── settings.py                       # SERVICE_TOKEN_* e SERVICE_CLIENT_SECRET_HASHES_*, com as validações por ambiente
│   ├── domain/
│   │   ├── audit.py                      # serviceTokenDenied, recurso `service`, chaves sensíveis novas
│   │   └── service_client.py             # novo: REGISTERED_SERVICES, formato do identificador e do hash
│   ├── application/
│   │   ├── signing_keys.py               # carga parametrizada para os dois conjuntos de chaves
│   │   ├── service_client_registry.py    # novo: cadastro e conferência do segredo em tempo constante
│   │   └── service_token_service.py      # novo: caso de uso da emissão, auditoria e logs
│   ├── api/
│   │   ├── dependencies.py               # conjunto de chaves de serviço, cadastro, serviço de emissão
│   │   ├── internal_auth.py              # novo: require_internal_consumer, como no files-api
│   │   ├── schemas/auth.py               # ServiceTokenRequest
│   │   └── routes/
│   │       ├── auth.py                   # issueServiceToken; rotas internas com require_internal_consumer; sai o 404
│   │       └── keys.py                   # getJwks com a união das chaves
│   └── main.py                           # tratadores das exceções da dependência: 401 AUTH_ACCESS_TOKEN_FAILED e 403 FORBIDDEN
└── tests/
    ├── unit/                             # cadastro, emissão, chaves, auditoria, configuração
    └── contract/                         # emissão, rotas internas, x-sura-consumidor, ServiceIdentifier, getJwks e verificador
```

**Decisão de estrutura**: tudo dentro de `services/auth-api`, nas camadas do padrão dos serviços Python. Regras puras do cadastro (formato e lista) no domínio; conferência e emissão na aplicação; HTTP na API. O `sura-common` não muda.

## Acompanhamento de complexidade

Sem violação a justificar.
