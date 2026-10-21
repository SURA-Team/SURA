---
tipo: task
status: aprovado
identificador: TASK-USER-004
execucao: concluida
modulo:
  - usuarios
  - autenticacao-e-acessos
area: backend
atualizado_em: 2026-10-19
aprovado_por: João Emanuel Danielski
aprovado_em: 2026-10-20
tags:
  - tipo/task
  - status/aprovado
  - area/backend
  - modulo/usuarios
  - modulo/autenticacao-e-acessos
  - execucao/concluida
---

# TASK-USER-004 — Manter perfis e expô-los à Auth API

## Objetivo

Implementar no Serviço de Usuários a base do braço de Perfis e Permissões: guardar perfis, permissões registradas pelos serviços, vínculos entre perfil e permissão e vínculos entre usuário e perfil, criar o perfil `admin` na instalação, receber o registro do catálogo de permissões de cada serviço e devolver à Auth API os perfis e as permissões de um usuário.

## Contexto

Categoria: backend. Módulos: Usuários, a serviço de Autenticação e Acessos.

A revisão de 2026-10-02 do [ADR-007 — Modelo de autorização](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md) tornou o Serviço de Usuários, por meio do braço de Perfis e Permissões, proprietário do perfil de acesso (`role`), do vínculo entre perfil e permissão, com o escopo de cada permissão concedida, e do vínculo entre usuário e perfil. Cada serviço de domínio declara em código as próprias permissões e as registra no Serviço de Usuários na implantação. A revisão de 2026-10-02 do [ADR-013 — Identidade e papéis na autenticação](../../02-arquitetura/adrs/ADR-013-identidade-e-papeis-na-autenticacao.md) troca a enumeração fechada de papéis por códigos de perfil em lista aberta, com o perfil `admin` garantido desde a instalação.

O [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](../../02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md) acrescenta as regras que esta Task aplica: o `admin` recebe implicitamente todas as permissões registradas, o usuário nunca fica sem perfil (`RN-AUTH-12`), cada permissão do catálogo informa os escopos que aceita, a permissão que sai do catálogo é descontinuada e a descontinuação só é concluída depois que a Auth API confirma a invalidação do cache de autorização.

Esta Task substitui a [TASK-ORG-007](task-org-007-expor-papeis-e-permissoes-a-auth-api.md), que atribuía a mesma consulta a Estrutura Organizacional. A [TASK-AUTH-018](task-auth-018-resolucao-de-permissoes-com-cache-e-fail-closed.md) implementa o lado da Auth API, inclusive a operação de invalidação do cache que esta Task chama.

Com o ADR-007, este serviço passa a estar no caminho da emissão do token e de toda operação autorizada do SURA: sua indisponibilidade resulta em HTTP 503 no sistema inteiro.

## Repositório e branch

- **Repositório:** `SURA-Team/SURA`, onde o Serviço de Usuários já existe em `services/users-api`, criado pela [TASK-USER-001](task-user-001-expor-consulta-de-usuario-para-a-auth-api.md);
- **Branch de trabalho:** `backend/task-user-004-manter-perfis-e-expor-a-auth-api`, nos dois repositórios, conforme o [Guia de tarefas no ClickUp](../../00-governanca/guia-de-tarefas-no-clickup.md);
- **Branch base:** `dev` no `SURA` e `main` no `docs-sura`, conforme a seção 7 do [Guia de execução de tasks](../../00-governanca/guia-de-execucao-de-tasks.md);
- **Responsável:** João Emanuel Danielski, com o código de Guilherme Fischer.

## Escopo

- Persistir, no banco do Serviço de Usuários, perfis, permissões registradas com os escopos que cada uma aceita (`allowedScopes`) e a marca de descontinuação, vínculos entre perfil e permissão, com `scope` opcional, e vínculos entre usuário e perfil;
- criar o perfil `admin`, com código `admin`, na instalação do serviço, sem depender de cadastro;
- implementar `registerPermissionCatalog` (`PUT /permission-catalogs/{service}`), do [Contrato OpenAPI — Usuários](../../04-contratos/openapi/usuarios.openapi.yaml): substituição completa e idempotente do catálogo do serviço, validação do prefixo e do formato dos códigos, descontinuação das permissões ausentes, invalidação de todo o cache de autorização na Auth API quando houver descontinuação e evento de auditoria;
- implementar `getUserAuthorization` (`GET /users/{id}/authorization`), do mesmo contrato: os códigos dos perfis (`roles`) e as permissões de um usuário, cada permissão com `code` e `scope` opcional, com as regras de união, do `admin` e da situação do usuário descritas no contrato.

## Fora do escopo

- Telas e operações de gestão de perfis, como criar, listar, detalhar e buscar perfis, vincular permissões a perfis, perfis do cargo e vincular perfil a usuário, que dependem das Feature Specs listadas no inventário da [TASK-DOC-032](../documentacao/task-doc-032-definir-funcionalidades-de-usuarios-estrutura-e-arquivos.md);
- o comando de implantação do administrador inicial, descrito no ADR-030 (ver Pendências);
- a regra do mínimo de dois administradores, que se aplica à remoção do `admin` e à inativação;
- cache, invalidação e *fail closed* dentro da Auth API, que ficam na TASK-AUTH-018;
- o registro do catálogo de permissões dentro de cada serviço de domínio, que pertence a cada serviço;
- a resolução de quais registros pertencem à cadeia de gestão de um usuário (`managementChain`), que o ADR-007 mantém em Estrutura Organizacional;
- a avaliação do escopo condicional dentro de cada serviço de domínio;
- a recusa de consumidor não previsto no contrato em `getUserAuthorization` e `registerPermissionCatalog`, que, por decisão de Eduardo Kipper em 2026-10-18, registrada no [docs-sura#107](https://github.com/SURA-Team/docs-sura/pull/107), passa para a Task que implementar o ADR de autenticação entre serviços (ver Pendências).

## Regras e referências

- [ADR-007 — Modelo de autorização](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md);
- [ADR-013 — Identidade e papéis na autenticação](../../02-arquitetura/adrs/ADR-013-identidade-e-papeis-na-autenticacao.md);
- [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](../../02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md), seções "Perfil `admin`", "Invalidação do cache de autorização" e "Registro do catálogo de permissões";
- [ADR-001 — Persistência por microsserviço](../../02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md);
- [ADR-008 — Retenção e integridade da auditoria](../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md);
- [ADR-021 — Mocks de dependências entre serviços](../../02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md);
- [Contrato OpenAPI — Usuários](../../04-contratos/openapi/usuarios.openapi.yaml): `getUserAuthorization` e `registerPermissionCatalog`;
- [Contrato OpenAPI — Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml): `invalidateAuthorizationCache` (`POST /auth/authorization-cache/invalidations`);
- [Regras de negócio de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/regras-de-negocio.md), `RN-AUTH-01` e `RN-AUTH-12`;
- [HLD geral do SURA, seção 5.4](../../02-arquitetura/hld/hld-geral-sura.md#54-comunicação-entre-serviços);
- [TASK-USER-001 — Expor a consulta de usuário para a Auth API](task-user-001-expor-consulta-de-usuario-para-a-auth-api.md), que cria o Serviço de Usuários.

## Dependências

Bloqueada por:

- [TASK-DOC-031 — Registrar perfis e permissões no contrato de Usuários](../documentacao/task-doc-031-registrar-papeis-e-permissoes-no-contrato-de-estrutura.md), que define as duas operações. Concluída;
- [TASK-USER-001 — Expor a consulta de usuário para a Auth API](task-user-001-expor-consulta-de-usuario-para-a-auth-api.md), que cria o serviço. O código está na `dev` do `SURA`, mas a Task ainda não registra a conclusão.

Depende, sem bloquear:

- da operação `invalidateAuthorizationCache`, implementada pela TASK-AUTH-018. Como a TASK-AUTH-018 depende desta Task, esta usa o mock de dependência da Auth API gerado a partir do contrato, conforme o ADR-021, e a verificação contra a Auth API real fica para depois da TASK-AUTH-018.

Desbloqueia:

- [TASK-AUTH-018 — Resolver permissões no Serviço de Usuários com cache e fail closed](task-auth-018-resolucao-de-permissoes-com-cache-e-fail-closed.md).

## Requisitos técnicos

- Os dados de perfil, permissão registrada e vínculos vivem apenas no banco do Serviço de Usuários;
- o braço de Perfis e Permissões não cria códigos de permissão: só guarda os registrados pelos serviços;
- os códigos de perfil são estáveis e em minúsculas, conforme o ADR-013;
- `scope` só assume os cinco valores do ADR-007: `self`, `team`, `sector`, `property` e `managementChain`;
- um código de permissão descontinuado não é apagado nem reutilizado, conforme o ADR-030;
- a operação consultada pela Auth API é somente leitura e idempotente, o que permite retentativa;
- o identificador de correlação recebido é propagado aos logs e à chamada de invalidação.

## Critérios de aceite

- [x] Em um banco recém-criado, o perfil com código `admin` existe sem nenhum cadastro manual.
- [x] Um serviço registra o próprio catálogo, e as permissões passam a constar no Serviço de Usuários com os escopos aceitos informados.
- [x] Registrar o mesmo catálogo duas vezes não duplica permissões, não descontinua nenhuma e não chama a invalidação.
- [x] Um catálogo com código de prefixo diferente de `{service}` retorna HTTP 400 com `VALIDATION_ERROR`, e nada muda.
- [x] Uma permissão registrada antes e ausente do novo catálogo é descontinuada, sai dos perfis em que estava e consta de `discontinued` na resposta.
- [x] Um catálogo que inclui um código descontinuado é recusado, e nada muda.
- [x] Quando o registro descontinua permissão, o serviço chama `POST /auth/authorization-cache/invalidations` com `all: true`, propagando o identificador de correlação recebido, e só responde HTTP 200 depois da confirmação.
- [x] Com a Auth API indisponível nesse caso, a resposta é HTTP 503 com `SERVICE_UNAVAILABLE`, e nada muda.
- [x] Todo registro de catálogo gera evento de auditoria com as permissões incluídas e descontinuadas.
- [x] A consulta da Auth API devolve os códigos dos perfis do usuário e as permissões desses perfis no formato `UserAuthorizationEnvelope` do contrato.
- [x] Todo código de perfil devolvido está em minúsculas e aparece uma única vez.
- [x] Todo valor de `scope` devolvido pertence ao conjunto de cinco valores do ADR-007.
- [x] Um código concedido sem escopo por algum perfil aparece uma única vez, sem `scope`; senão, aparece uma vez por escopo distinto.
- [x] Um usuário com o `admin` recebe todas as permissões registradas e não descontinuadas, sem `scope`.
- [x] Nenhuma permissão descontinuada é devolvida.
- [x] A consulta de usuário inexistente retorna HTTP 404 com `USER_NOT_FOUND`.
- [x] A consulta de usuário em `invitation_expired`, `invitation_cancelled`, `inactive` ou `blocked` retorna HTTP 409 com `USER_INVALID_STATE`.

## Estado da entrega

Código: [SURA#68](https://github.com/SURA-Team/SURA/pull/68), de Guilherme Fischer, mesclado na `dev` em 2026-10-18. Os 148 testes do `users-api` passam na `dev` (`a575617`).

| Critério | Situação | Evidência |
|---|---|---|
| `admin` existe num banco novo | Atendido | teste de migração `test_BancoRecemCriadoJaTemOPerfilAdmin` |
| Registro do catálogo com escopos; mesmo catálogo duas vezes sem duplicar nem invalidar | Atendido | `test_registro_grava_o_catalogo_com_os_escopos_aceitos` e `test_registrar_o_mesmo_catalogo_nao_duplica_nem_invalida` |
| Prefixo divergente → 400 `VALIDATION_ERROR`, nada muda | Atendido | `test_catalogo_invalido_retorna_400_e_nada_muda` |
| Descontinuação, saída dos perfis e `discontinued` na resposta | Atendido | `test_permissao_ausente_e_descontinuada_e_sai_dos_perfis` |
| Código descontinuado recusado | Atendido | `test_codigo_descontinuado_nao_volta_ao_catalogo`: HTTP 400 `VALIDATION_ERROR` com `field: code` (ver Pendências) |
| Invalidação com `all: true` e correlação, 200 só depois da confirmação | Atendido | `test_AuthApiCacheInvalidator.py` (`test_EnviaAllEOIdentificadorDeCorrelacao` e `test_SemConfirmacaoLevantaIndisponibilidade`) e `test_permissao_ausente_e_descontinuada_e_sai_dos_perfis` |
| Auth API fora → 503 `SERVICE_UNAVAILABLE`, nada muda | Atendido | `test_auth_api_indisponivel_na_descontinuacao_retorna_503_e_nada_muda` |
| Auditoria com incluídas e descontinuadas | Atendido | `test_registro_gera_evento_de_auditoria` |
| `getUserAuthorization`: envelope, perfis, escopos, união, `admin`, descontinuadas, 404 e 409 | Atendido | `test_consulta_devolve_perfis_e_a_uniao_das_permissoes`, `test_permissao_irrestrita_em_algum_perfil_sai_uma_vez_sem_escopo`, `test_admin_recebe_todas_as_permissoes_ativas_sem_escopo`, `test_permissao_descontinuada_nunca_e_devolvida`, `test_codigos_de_perfil_em_minusculas_sem_repeticao_e_escopos_do_adr_007`, `test_usuario_inexistente_retorna_404` e `test_situacao_que_nao_inicia_sessao_retorna_409` |

Os testes de contrato estão em `services/users-api/tests/contract/test_authorization_contract.py`; os do cliente de invalidação, em `services/users-api/tests/unit/`.

A recusa de consumidor não previsto saiu desta Task, como registrado em "Fora do escopo". Usuário sem perfil responde, provisoriamente, HTTP 409 `USER_INVALID_STATE` (*fail closed*), enquanto a pendência correspondente não é decidida.

## Pendências

> **PENDENTE:** definir como a chamada entre serviços é identificada e autorizada. Nenhum documento aprovado define a autenticação serviço a serviço; a mesma pendência consta da TASK-USER-001, da TASK-AUTH-018 e da TASK-ORG-007. Registrar a decisão, preferencialmente em ADR. A Task que implementar esse ADR recebe a recusa de consumidor não previsto nas duas operações desta Task, por decisão de Eduardo Kipper em 2026-10-18, registrada no [docs-sura#107](https://github.com/SURA-Team/docs-sura/pull/107), e a chamada autenticada à Auth API. Essa Task ainda não foi criada.

> **PENDENTE:** definir a resposta de `getUserAuthorization` para um usuário em situação que inicia sessão, mas sem nenhum perfil. O contrato diz que `roles` nunca vem vazio e a `RN-AUTH-12` exige ao menos um perfil, mas nenhuma fonte define o que a consulta devolve se o dado estiver inconsistente. A versão anterior desta Task previa listas vazias, o que contradiz o contrato. Até a decisão, o código responde HTTP 409 `USER_INVALID_STATE` (*fail closed*), e a Auth API recusa a sessão.

> **PENDENTE:** definir qual Task implementa o comando de implantação do administrador inicial descrito no ADR-030. Ele cria o usuário convidado e depende da emissão da senha temporária pela Auth API (ADR-026), o que ultrapassa a base de perfis desta Task. A pendência da versão anterior sobre o vínculo inicial do `admin` foi resolvida pelo ADR-030.

> **PENDENTE:** confirmar o código de erro da recusa de um código descontinuado no registro do catálogo. O contrato diz que ele não pode voltar ao catálogo, mas só declara `VALIDATION_ERROR` para o prefixo divergente.
