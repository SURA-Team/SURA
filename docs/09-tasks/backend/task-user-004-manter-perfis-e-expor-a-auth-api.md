---
tipo: task
status: aprovado
identificador: TASK-USER-004
execucao:
modulo:
  - usuarios
  - autenticacao-e-acessos
area: backend
atualizado_em: 2026-10-16
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-16
tags:
  - tipo/task
  - status/aprovado
  - area/backend
  - modulo/usuarios
  - modulo/autenticacao-e-acessos
---

# TASK-USER-004 — Manter perfis e expô-los à Auth API

## Objetivo

Implementar no Serviço de Usuários a base do braço de Perfis e Permissões: guardar perfis, permissões registradas pelos serviços, vínculos entre perfil e permissão e vínculos entre usuário e perfil, criar o perfil `admin` na instalação, receber o registro do catálogo de permissões de cada serviço e devolver à Auth API os perfis e as permissões de um usuário.

## Contexto

Categoria: backend. Módulos: Usuários, a serviço de Autenticação e Acessos.

A revisão de 2026-10-02 do [ADR-007 — Modelo de autorização](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md) tornou o Serviço de Usuários, por meio do braço de Perfis e Permissões, proprietário do perfil de acesso (`role`), do vínculo entre perfil e permissão, com o escopo de cada permissão concedida, e do vínculo entre usuário e perfil. Cada serviço de domínio declara em código as próprias permissões e as registra no Serviço de Usuários na implantação. A revisão de 2026-10-02 do [ADR-013 — Identidade e papéis na autenticação](../../02-arquitetura/adrs/ADR-013-identidade-e-papeis-na-autenticacao.md) troca a enumeração fechada de papéis por códigos de perfil em lista aberta, com o perfil `admin` garantido desde a instalação.

Esta Task substitui a [TASK-ORG-007](task-org-007-expor-papeis-e-permissoes-a-auth-api.md), que atribuía a mesma consulta a Estrutura Organizacional. A [TASK-AUTH-018](task-auth-018-resolucao-de-permissoes-com-cache-e-fail-closed.md) implementa o lado da Auth API.

Com o ADR-007, este serviço passa a estar no caminho da emissão do token e de toda operação autorizada do SURA: sua indisponibilidade resulta em HTTP 503 no sistema inteiro.

O [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](../../02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md) acrescenta os **perfis do cargo**, guardados neste serviço pelo identificador do cargo de Estrutura Organizacional. Eles são um modelo: o convidado recebe uma cópia deles, a transferência os sugere, e mudar os perfis do cargo não altera quem já o ocupa. O mesmo ADR exige ao menos dois administradores ativos e define as travas da transferência e da inativação pela árvore de cargos. Os perfis do cargo são editados em Vínculos → Cargos ([FEAT-ORG-008](../../03-modulos/estrutura-organizacional/features/feat-org-008-vinculos.md)), e os perfis da pessoa, na tela do usuário, por decisão de Eduardo Kipper de 2026-10-09, registrada na [TASK-DOC-043](../documentacao/task-doc-043-documentar-o-menu-de-vinculos.md).

## Escopo

- Persistir, no banco do Serviço de Usuários, perfis, permissões registradas, vínculos entre perfil e permissão, com `scope` opcional, e vínculos entre usuário e perfil;
- criar o perfil `admin`, com código `admin`, na instalação do serviço, sem depender de cadastro;
- implementar a operação de registro do catálogo de permissões de um serviço, definida na [TASK-DOC-031](../documentacao/task-doc-031-registrar-papeis-e-permissoes-no-contrato-de-estrutura.md);
- implementar a operação que devolve à Auth API os códigos dos perfis (`roles`) e as permissões de um usuário, cada permissão com `code` e `scope` opcional, definida na TASK-DOC-031;
- restringir o acesso às duas operações aos consumidores previstos no contrato;
- persistir os perfis do cargo pelo identificador do cargo e implementar `getJobTitleRoles` e `replaceJobTitleRoles`: a lista tem ao menos um perfil, não aceita o `admin` e só aceita cargo ativo em Estrutura Organizacional; a mudança não altera os perfis de quem já ocupa o cargo nem invalida o cache de ninguém;
- garantir ao menos dois administradores ativos: recusar a retirada do `admin` e a inativação de usuário com o `admin` que deixariam menos de dois, e só aceitar a atribuição ou a retirada do `admin` feita por quem tem o `admin`;
- aplicar à transferência e à inativação as travas do ADR-030: o cargo atual do usuário precisa ser inferior ao de quem executa, consultando a árvore de cargos em Estrutura Organizacional (`getJobTitleAncestors`), exceto para quem tem o `admin`; um usuário com o `admin` só é transferido ou inativado por quem também o tem. A recusa é HTTP 403 com `FORBIDDEN`.

## Fora do escopo

- Telas e operações de gestão de perfis, como criar, listar, detalhar e buscar perfis, vincular permissões a perfis e vincular perfil a usuário, que dependem das Feature Specs listadas no inventário da [TASK-DOC-032](../documentacao/task-doc-032-definir-funcionalidades-de-usuarios-estrutura-e-arquivos.md), exceto as regras do `admin` e dos perfis do cargo listadas no escopo;
- as telas do menu Vínculos, na [TASK-ORG-018](../frontend/task-org-018-telas-de-vinculos.md);
- o aviso fixo aos administradores enquanto houver um único administrador ativo, que é de tela;
- cache, invalidação e *fail closed*, que ficam na Auth API, na TASK-AUTH-018;
- o registro do catálogo de permissões dentro de cada serviço de domínio, que pertence a cada serviço;
- a resolução de quais registros pertencem à cadeia de gestão de um usuário (`managementChain`), que o ADR-007 mantém em Estrutura Organizacional;
- a avaliação do escopo condicional dentro de cada serviço de domínio.

## Regras e referências

- [ADR-007 — Modelo de autorização](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md), revisão de 2026-10-02 (aguarda aprovação);
- [ADR-013 — Identidade e papéis na autenticação](../../02-arquitetura/adrs/ADR-013-identidade-e-papeis-na-autenticacao.md), revisão de 2026-10-02 (aguarda aprovação);
- [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](../../02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md);
- [Contrato OpenAPI de Usuários](../../04-contratos/openapi/usuarios.openapi.yaml), operações `getJobTitleRoles`, `replaceJobTitleRoles` e `replaceUserRoles`, e [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml), operação `getJobTitleAncestors`;
- [ADR-001 — Persistência por microsserviço](../../02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md);
- [ADR-021 — Mocks de dependências entre serviços](../../02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md);
- [Regras de negócio de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/regras-de-negocio.md), `RN-AUTH-12`;
- [HLD geral do SURA, seção 5.4](../../02-arquitetura/hld/hld-geral-sura.md#54-comunicação-entre-serviços);
- [TASK-USER-001 — Expor a consulta de usuário para a Auth API](task-user-001-expor-consulta-de-usuario-para-a-auth-api.md), que cria o Serviço de Usuários.

## Dependências

Bloqueada por:

- [TASK-DOC-031 — Registrar perfis e permissões no contrato de Usuários](../documentacao/task-doc-031-registrar-papeis-e-permissoes-no-contrato-de-estrutura.md), que define as duas operações;
- [TASK-USER-001 — Expor a consulta de usuário para a Auth API](task-user-001-expor-consulta-de-usuario-para-a-auth-api.md), que cria o serviço.

Desbloqueia:

- [TASK-AUTH-018 — Resolver permissões no Serviço de Usuários com cache e fail closed](task-auth-018-resolucao-de-permissoes-com-cache-e-fail-closed.md).

## Requisitos técnicos

- Os dados de perfil, permissão registrada e vínculos vivem apenas no banco do Serviço de Usuários;
- o braço de Perfis e Permissões não cria códigos de permissão: só guarda os registrados pelos serviços;
- os códigos de perfil são estáveis e em minúsculas, conforme o ADR-013;
- `scope` só assume os cinco valores do ADR-007: `self`, `team`, `sector`, `property` e `managementChain`;
- a operação consultada pela Auth API é somente leitura e idempotente, o que permite retentativa;
- o identificador de correlação recebido é propagado aos logs.

## Critérios de aceite

- [ ] Em um banco recém-criado, o perfil com código `admin` existe sem nenhum cadastro manual.
- [ ] Um serviço registra o próprio catálogo, e as permissões passam a constar no Serviço de Usuários.
- [ ] Registrar o mesmo catálogo duas vezes não duplica permissões.
- [ ] A consulta da Auth API devolve os códigos dos perfis do usuário e as permissões desses perfis, conforme o contrato da TASK-DOC-031.
- [ ] Todo código de perfil devolvido está em minúsculas.
- [ ] Todo valor de `scope` devolvido pertence ao conjunto de cinco valores do ADR-007.
- [ ] Uma permissão irrestrita é devolvida sem `scope`.
- [ ] Um usuário sem perfil recebe listas vazias, e não erro.
- [ ] Uma chamada de consumidor não previsto no contrato é recusada.
- [ ] `replaceJobTitleRoles` recusa lista vazia, o `admin` e cargo inativo, e a mudança não altera os perfis de quem já ocupa o cargo.
- [ ] A retirada do `admin` ou a inativação de usuário com o `admin` que deixaria menos de dois administradores ativos é recusada.
- [ ] Quem não tem o `admin` não atribui nem retira o `admin`.
- [ ] A transferência ou a inativação de usuário cujo cargo não é inferior ao de quem executa, sem o `admin`, retorna HTTP 403 com `FORBIDDEN`.
- [ ] Um usuário com o `admin` só é transferido ou inativado por quem também tem o `admin`.

## Pendências

> **PENDENTE:** definir como a chamada entre serviços é identificada e autorizada. Nenhum documento aprovado define a autenticação serviço a serviço, e a mesma pendência constava da TASK-ORG-007. Registrar a decisão antes de implementar o critério de recusa.

O ADR-030 definiu que o primeiro usuário recebe o `admin` por um comando de implantação do Serviço de Usuários.

> **PENDENTE:** definir em qual Task o comando de implantação do administrador inicial do ADR-030 é implementado.

> **PENDENTE:** definir em quais Tasks as operações de transferência e de inativação chamam as travas do ADR-030; a [TASK-USER-002](task-user-002-inativar-usuario-com-revogacao-imediata.md) implementa a inativação, e a transferência ainda não tem Task de backend.

> **PENDENTE:** o repositório e a branch de trabalho não estão definidos. O Serviço de Usuários ainda não existe no repositório de backend.
