---
tipo: overview
aliases:
  - Autenticação e Acessos
  - Overview de Autenticação e Acessos
status: aprovado
modulo: autenticacao-e-acessos
area: produto
atualizado_em: 2026-12-04
tags:
  - tipo/overview
  - status/aprovado
  - modulo/autenticacao-e-acessos
  - area/produto
---
# Autenticação e Acessos

## Objetivo

O módulo de Autenticação e Acessos valida a identidade dos usuários, mantém o ciclo de vida das sessões e fornece as informações necessárias para que os demais módulos autorizem operações protegidas.

Este Overview reorganiza o conteúdo do documento legado `REQUISITOS - Módulo de Autenticação e Acesso.pdf`, complementado pelo documento legado `Protótipo de Alto Nível` (versão 1.0 de 05/03/2026), cuja arquitetura está no [HLD do módulo de Autenticação e Acessos](hld-do-modulo.md). O conteúdo importado permanece **em revisão** até que as pendências registradas sejam validadas.

## Limites e responsabilidades

### Responsabilidades do módulo

- autenticar usuários por e-mail e senha;
- emitir, renovar e invalidar tokens de acesso e de renovação;
- encerrar sessões e renová-las pelo uso, com janela de inatividade e teto absoluto;
- iniciar e concluir a redefinição de senha e permitir a alteração de senha pelo usuário autenticado;
- emitir, enviar e revogar a senha temporária do convite e exigir a troca no primeiro acesso, conforme o [ADR-026](../../02-arquitetura/adrs/ADR-026-convite-e-credencial-temporaria.md) (status: Proposto);
- aplicar o controle de acesso definido para perfis e permissões;
- bloquear temporariamente tentativas de autenticação conforme a regra vigente;
- produzir eventos de auditoria relacionados a autenticação, sessão, senha e acesso negado.

### Fora dos limites do módulo

- manter os dados cadastrais e a situação funcional do usuário, responsabilidade do módulo de Usuários;
- definir cargos, hierarquias e vínculos organizacionais;
- manter a política corporativa de retenção de logs;
- definir propriedades visuais, navegação e mensagens das interfaces;
- substituir a autorização específica que cada serviço deve executar sobre suas próprias operações.

## Conceitos principais

| Conceito | Uso no módulo | Fonte ou pendência |
| --- | --- | --- |
| Usuário | Identidade cuja credencial e situação são verificadas | Dados cadastrais pertencem ao módulo de Usuários |
| Usuário autenticado | Objeto `User`, com `id`, `email` e `roles`, devolvido pelo login e pela raiz `/auth/me`: `GET /auth/me` para a identidade e `GET /auth/me/permissions` para as permissões efetivas | Objeto e raiz definidos no [ADR-013](../../02-arquitetura/adrs/ADR-013-identidade-e-papeis-na-autenticacao.md) |
| Sessão | Vínculo usado para controlar renovação, inatividade e encerramento do acesso | Janela deslizante de 30 minutos e teto absoluto de 12 horas definidos no [ADR-005](../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md) |
| Access token | Credencial de curta duração usada nas requisições autenticadas | JWT RS256 com validade de 15 minutos e claims definidas no ADR-005 |
| Refresh token | Credencial usada para renovar o acesso sem novo login | Valor opaco com validade de 7 dias, rotação e detecção de reutilização definidas no ADR-005 |
| Perfil e permissão | Informações usadas para autorizar operações. `roles` é uma lista aberta de códigos de perfil, em minúsculas, nunca vazia; `admin` é o único código garantido, e o contrato não enumera os demais | O Serviço de Usuários é a fonte de verdade conforme o [ADR-007](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md); o vocabulário de papéis está no ADR-013 e a resposta de permissões no [ADR-019](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md) |
| Cargo (`jobTitle`) | Posição organizacional do colaborador | Fora deste módulo; catálogo definido no [ADR-020](../../02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md). Não participa da autorização e não deve ser chamado de `role` |
| Evento de auditoria | Registro de ações relevantes e seus resultados | Retenção e integridade definidas no [ADR-008](../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md) |

## Funcionalidades

| Grupo | Requisitos relacionados |
| --- | --- |
| Login e bloqueio | `RF-AUTH-01`, `RF-AUTH-06`, `RF-AUTH-10`, `RF-AUTH-11`, `RF-AUTH-12` e `RF-AUTH-13` |
| Tokens e sessão | `RF-AUTH-02`, `RF-AUTH-03`, `RF-AUTH-04`, `RF-AUTH-05`, `RF-AUTH-18`, `RF-AUTH-19` e `RF-AUTH-20` |
| Senha | `RF-AUTH-07`, `RF-AUTH-08`, `RF-AUTH-14`, `RF-AUTH-15`, `RF-AUTH-16`, `RF-AUTH-17` e `RF-AUTH-24` |
| Autorização | `RF-AUTH-09`, `RF-AUTH-21` e `RF-AUTH-22` |

`RF-AUTH-23` e `RF-AUTH-25`, relativos à confirmação de atividade da sessão, foram descontinuados pelo ADR-005.

Os requisitos completos estão em [Requisitos funcionais de Autenticação e Acessos](requisitos-funcionais.md) e as regras reutilizadas estão em [Regras de negócio de Autenticação e Acessos](regras-de-negocio.md).

### Feature Specs

A divisão abaixo reproduz as operações já desenvolvidas no serviço `auth-api` do repositório `SURA`. Cada Feature Spec registra o comportamento esperado, os critérios de aceite e os ajustes identificados na comparação entre a implementação e o [contrato OpenAPI de Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml).

| Feature | Situação da implementação | Documento |
| --- | --- | --- |
| Login por e-mail e senha | Implementada com ajustes pendentes | [FEAT-AUTH-001](features/feat-auth-001-login-por-email-e-senha.md) |
| Renovação do acesso com rotação do refresh token | Implementada com ajustes pendentes | [FEAT-AUTH-002](features/feat-auth-002-renovacao-do-acesso.md) |
| ~~Confirmação de atividade da sessão~~ | Obsoleta, descontinuada pelo ADR-005; a remoção do código está na [TASK-AUTH-015](../../09-tasks/backend/task-auth-015-sessao-deslizante.md) | [FEAT-AUTH-003](features/feat-auth-003-confirmacao-de-atividade-da-sessao.md) |
| Encerramento da sessão autenticada | Implementada com ajustes pendentes | [FEAT-AUTH-004](features/feat-auth-004-encerramento-de-sessao.md) |
| Identidade do usuário autenticado e janela da sessão | Implementada com ajustes pendentes | [FEAT-AUTH-005](features/feat-auth-005-identidade-do-usuario-autenticado.md) |
| Redefinição de senha | Implementada em duas etapas; o contrato prevê três | [FEAT-AUTH-006](features/feat-auth-006-redefinicao-de-senha.md) |
| Bloqueio do login por tentativas inválidas (`RF-AUTH-06`) | Implementada; definida pelo [ADR-041](../../02-arquitetura/adrs/ADR-041-bloqueio-de-login-por-tentativas-invalidas.md) | [FEAT-AUTH-001](features/feat-auth-001-login-por-email-e-senha.md) |
| Limite de requisições nas rotas de autenticação | Implementada | [FEAT-AUTH-007](features/feat-auth-007-limite-de-requisicoes-nas-rotas-de-autenticacao.md) |
| Auditoria dos eventos de autenticação | Implementada parcialmente | [FEAT-AUTH-008](features/feat-auth-008-auditoria-dos-eventos-de-autenticacao.md) |
| Primeiro acesso com senha temporária | Não implementada; definida pelo [ADR-026](../../02-arquitetura/adrs/ADR-026-convite-e-credencial-temporaria.md) (status: Proposto) | [FEAT-AUTH-009](features/feat-auth-009-primeiro-acesso-com-senha-temporaria.md) |

Capacidades previstas e ainda não desenvolvidas: alteração de senha autenticada (`RF-AUTH-24`), notificações ao suporte (`RF-AUTH-13` e `RF-AUTH-22`) e permissões efetivas do usuário autenticado (`RF-AUTH-09`).

As tasks decorrentes estão em [tasks do SURA](../../09-tasks/README.md), nas categorias `backend` e `documentacao`.

## Integrações

| Dependência | Finalidade | Situação |
| --- | --- | --- |
| Módulo de Usuários | Consultar identidade e situação do usuário e receber os comandos de emissão e revogação da credencial temporária do convite, conforme o ADR-026 | Contrato ainda não documentado; movimentação e inativação atribuídas ao Serviço de Usuários no [ADR-016](../../02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md) |
| Perfis e permissões | Obter dados usados na autorização | Responsabilidade definida no [ADR-007](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md); contrato de integração ainda não documentado |
| Canal de redefinição de senha | Entregar o código de redefinição | O [ADR-014](../../02-arquitetura/adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md) define somente e-mail; a integração ainda precisa ser detalhada |
| Plataforma de logs e auditoria | Receber eventos técnicos e funcionais | Política definida no [ADR-008](../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md); integração operacional ainda precisa ser detalhada |
| Gateway de API | Expor e proteger as interfaces públicas | Definido no HLD geral e no [ADR-002](../../02-arquitetura/adrs/ADR-002-execucao-dos-microsservicos-em-conteineres-gerenciados.md): WAF e gateway de API com integração privada ao serviço em contêineres gerenciados. A descrição legada com balanceador de carga e Nginx está registrada como histórico no [HLD do módulo](hld-do-modulo.md#plataforma-de-execução) |
| Redis | Limite de requisições e cache de autorização | Adotado pelo [ADR-009](../../02-arquitetura/adrs/ADR-009-redis-para-limite-de-requisicoes-e-cache.md) |

## Documentos relacionados

O índice completo do módulo — documentos de produto, arquitetura, contratos, experiência do usuário e tasks — está em [Módulo — Autenticação e Acessos](../../00-governanca/areas/modulo-autenticacao-e-acessos.md).

Este Overview cita ao longo do texto as decisões que sustentam cada afirmação. As referências abaixo afetam o módulo e não aparecem em nenhuma outra seção deste documento:

- [Requisitos não funcionais de Autenticação e Acessos](../../02-arquitetura/requisitos-nao-funcionais/autenticacao-e-acessos.md), com as metas de segurança, disponibilidade, desempenho e auditoria
- [HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md), que situa o módulo na arquitetura do sistema
- [ADR-006 — Proteção e armazenamento de senhas](../../02-arquitetura/adrs/ADR-006-protecao-e-armazenamento-de-senhas.md)
- [ADR-011 — Validação HTTP 400 segura e estrita](../../02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md)
- [ADR-012 — Versionamento público em `/api/v1`](../../02-arquitetura/adrs/ADR-012-versionamento-publico-api-v1.md)

## Pendências

> **PENDENTE:** validar os requisitos, regras, limites numéricos e notificações importados do documento legado.

> **PENDENTE:** documentar, nos artefatos de UX/UI correspondentes, os fluxos, estados, mensagens e referências do Figma para login, recuperação e alteração de senha e logout.

> **PENDENTE:** revisar o [contrato OpenAPI de Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml) contra os requisitos e os ADRs relacionados após a aprovação de ambos. O contrato foi publicado a partir do contrato de API do SURA 1.0.0 e mantém suas lacunas registradas em `x-sura-pendencia`.

> **PENDENTE:** validar com Produto a divisão das funcionalidades em Feature Specs. A divisão registrada acima foi derivada das operações já desenvolvidas no serviço `auth-api` e das operações publicadas no contrato, e não de uma decisão de Produto.

> **PENDENTE:** substituir o fluxo implementado em duas etapas pelo fluxo de três etapas com código de seis dígitos definido no [ADR-014](../../02-arquitetura/adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md). A implementação está encaminhada na [TASK-AUTH-027](../../09-tasks/backend/task-auth-027-recuperacao-de-senha-em-tres-etapas.md), e a diferença atual permanece registrada em [FEAT-AUTH-006](features/feat-auth-006-redefinicao-de-senha.md).

> **PENDENTE:** migrar a implementação de `PascalCase` para `camelCase`, conforme o [ADR-010](../../02-arquitetura/adrs/ADR-010-camel-case-contratos-publicos.md), pela [TASK-AUTH-023](../../09-tasks/backend/task-auth-023-migrar-para-camelcase-e-api-v1.md) e pela [TASK-AUTH-024](../../09-tasks/frontend/task-auth-024-acompanhar-migracao-no-aplicativo.md).

> **PENDENTE:** validar com Produto as capacidades definidas pelos ADRs `ADR-013`, `ADR-014` e `ADR-019` que ainda não possuem requisito funcional: consultar a identidade do usuário autenticado, validar o código de redefinição em etapa própria, reenviar o código e consultar as permissões efetivas. Os requisitos correspondentes só devem ser criados após essa validação.

O [ADR-007](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md), na revisão de 2026-10-02, define o Serviço de Usuários, por meio do braço de Perfis e Permissões, como proprietário de perfis, permissões registradas e vínculos de acesso; a Auth API consulta esses dados e expõe papéis e permissões ao restante do SURA.

---

**Área:** [Produto](../../00-governanca/areas/area-produto.md) · **Módulo:** [Autenticação e Acessos](../../00-governanca/areas/modulo-autenticacao-e-acessos.md)
