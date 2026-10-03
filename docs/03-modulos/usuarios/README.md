---
tipo: overview
aliases:
  - Usuários
  - Overview de Usuários
status: aprovado
modulo: usuarios
area: produto
atualizado_em: 2026-10-03
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-03
tags:
  - tipo/overview
  - status/aprovado
  - modulo/usuarios
  - area/produto
---

# Usuários

## Objetivo

O módulo de Usuários mantém o cadastro das pessoas que usam o SURA: dados cadastrais, situação, vínculo oficial com a estrutura organizacional e documentos. É também o dono da movimentação e da inativação dos colaboradores e, pela revisão de 2026-10-02 do ADR-007, dos perfis de acesso.

## Limites e responsabilidades

### Responsabilidades do módulo

- cadastrar usuários, com dados cadastrais, vínculo oficial e documentos;
- manter o e-mail e a situação do usuário, consultados pela Auth API no login e na renovação, conforme o [ADR-025 — Dados de usuário na autenticação](../../02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md);
- transferir e inativar colaboradores, conforme o [ADR-016 — Mutações de colaboradores no Serviço de Usuários](../../02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md). A inativação só é concluída depois que a Auth API confirma a revogação das sessões, conforme o ADR-025;
- fornecer a Estrutura Organizacional os vínculos e as contagens de colaboradores, conforme o ADR-016;
- manter, no braço de Perfis e Permissões, os perfis de acesso, os vínculos entre perfil e permissão e os vínculos entre usuário e perfil, conforme o [ADR-007 — Modelo de autorização](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md);
- emitir eventos de auditoria das alterações de cadastro, conforme o [ADR-008 — Retenção e integridade da auditoria](../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md).

### Fora dos limites do módulo

- guardar e verificar a credencial do usuário, responsabilidade de Autenticação e Acessos, conforme o ADR-025;
- propriedades, setores, cargos, responsáveis e hierarquia, responsabilidade de Estrutura Organizacional;
- resolver a cadeia de gestão (`managementChain`), responsabilidade de Estrutura Organizacional, conforme o ADR-007;
- definir as permissões de cada módulo: cada serviço declara e registra as próprias, conforme a revisão de 2026-10-02 do ADR-007;
- guardar os documentos do usuário, responsabilidade do módulo de Arquivos, conforme o [ADR-015 — Fotos pelo Serviço de Arquivos](../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md).

## Conceitos principais

| Conceito | Uso no módulo | Fonte ou pendência |
| --- | --- | --- |
| Usuário | Pessoa cadastrada no SURA, com dados cadastrais e situação | ADR-025 |
| Situação | Condição que permite ou impede o acesso | ADR-025; `RN-AUTH-01` e `RN-AUTH-03`. Os valores ativo, pendente, inativo e bloqueado vêm do Mapa do Módulo (em revisão) |
| Pré-cadastro | Registro inicial da pessoa, com nome, breve descrição, telefone, e-mail e CPF opcional | Decisões de Eduardo Kipper: nome, descrição e CPF em 2026-10-02; fluxo em 2026-10-03, em que o gerente envia e o RH analisa, solicita os dados ao candidato e faz o cadastro, sem aprovação |
| Vínculo oficial | Uma propriedade, um setor e um cargo, sempre completos e compatíveis | `RB-GCA-097` a `RB-GCA-099-D` das [Regras de negócio de Estrutura Organizacional](../estrutura-organizacional/regras-de-negocio.md) (em revisão) |
| Gestor | Derivado da estrutura organizacional, e não cadastrado | `RB-GCA-105` (em revisão) |
| Perfil de acesso (`role`) | Conjunto de permissões atribuído ao usuário; sem limite de quantidade, com `admin` garantido | ADR-007 e [ADR-013 — Identidade e papéis na autenticação](../../02-arquitetura/adrs/ADR-013-identidade-e-papeis-na-autenticacao.md) |
| Permissão e escopo | Ação permitida, irrestrita ou condicional a `self`, `team`, `sector`, `property` ou `managementChain` | ADR-007 |
| Lista restritiva | Impedimento aplicado conforme o motivo da inativação | `PENDENTE`: nenhuma fonte define a lista |

## Funcionalidades

O módulo não tem requisitos funcionais próprios. As funcionalidades vêm da lista informada por Eduardo Kipper e Bianca Volpato em 2026-10-02, organizada no [Inventário de funcionalidades — Gestão de Cadastros, Acessos e Arquivos](../../01-produto/visao-e-estrategia/inventario-de-funcionalidades-de-cadastros-acessos-e-arquivos.md), produzido pela [TASK-DOC-032](../../09-tasks/documentacao/task-doc-032-definir-funcionalidades-de-usuarios-estrutura-e-arquivos.md). O recorte do MVP é o registrado nesse inventário.

| Grupo | Funcionalidades | Recorte |
| --- | --- | --- |
| Cadastro | Cadastrar usuário com documentos | MVP |
| Cadastro | Pré-cadastro e link de acesso | Posterior |
| Consulta | Listar, detalhar e buscar usuários | MVP |
| Manutenção | Inativar com motivo e lista restritiva | MVP |
| Manutenção | Editar dados, transferir, inativar pela propriedade e histórico | Posterior |
| Perfis e Permissões | Criar, listar, detalhar e buscar perfis, vincular permissões ao perfil, vincular perfil ao usuário e histórico do perfil | Posterior |

A busca é feita dentro de cada módulo, conforme o recorte do MVP feito por Bianca Volpato em 2026-10-02. A busca global entre módulos não faz parte do MVP e está registrada como proposta no [Discovery de busca global entre módulos](../../01-produto/discovery-e-pesquisas/discovery-de-busca-global-entre-modulos.md).

### Feature Specs

| Feature | Situação da implementação | Documento |
| --- | --- | --- |
| Pré-cadastro de usuário | Fora do MVP | [FEAT-USER-001](features/feat-user-001-pre-cadastro-de-usuario.md) |
| Cadastro de usuário com documentos | Não implementada; prevista na [TASK-USER-005](../../09-tasks/backend/task-user-005-implementar-cadastro-de-usuario.md) | [FEAT-USER-002](features/feat-user-002-cadastro-de-usuario-com-documentos.md) |
| Link de acesso para o novo usuário | Fora do MVP | [FEAT-USER-003](features/feat-user-003-link-de-acesso.md) |
| Consulta e edição de usuários | Não implementada; listagem e detalhe previstos na [TASK-USER-006](../../09-tasks/backend/task-user-006-implementar-listagem-detalhe-e-busca-de-usuarios.md) | [FEAT-USER-004](features/feat-user-004-consulta-e-edicao-de-usuarios.md) |
| Transferência de usuário | Fora do MVP | [FEAT-USER-005](features/feat-user-005-transferencia-de-usuario.md) |
| Inativação de usuário com motivo e lista restritiva | Não implementada; inativação na [TASK-USER-002](../../09-tasks/backend/task-user-002-inativar-usuario-com-revogacao-imediata.md) e motivo na [TASK-USER-007](../../09-tasks/backend/task-user-007-registrar-motivo-na-inativacao.md) | [FEAT-USER-006](features/feat-user-006-inativacao-de-usuario.md) |
| Histórico de usuários e perfis | Fora do MVP | [FEAT-USER-007](features/feat-user-007-historico-de-usuarios-e-perfis.md) |
| Busca de usuários e perfis | Não implementada; busca de usuários na [TASK-USER-006](../../09-tasks/backend/task-user-006-implementar-listagem-detalhe-e-busca-de-usuarios.md) | [FEAT-USER-008](features/feat-user-008-busca-de-usuarios-e-perfis.md) |
| Gestão de perfis de acesso | Fora do MVP; base técnica na [TASK-USER-004](../../09-tasks/backend/task-user-004-manter-perfis-e-expor-a-auth-api.md) | [FEAT-USER-009](features/feat-user-009-gestao-de-perfis.md) |
| Vínculo de permissões ao perfil | Fora do MVP | [FEAT-USER-010](features/feat-user-010-vinculo-de-permissoes-ao-perfil.md) |
| Vínculo de perfil ao usuário | Fora do MVP | [FEAT-USER-011](features/feat-user-011-vinculo-de-perfil-ao-usuario.md) |

## Integrações

| Dependência | Finalidade | Situação |
| --- | --- | --- |
| Autenticação e Acessos | Fornecer e-mail e situação à Auth API, solicitar a revogação na inativação e fornecer perfis e permissões | Consultas na [TASK-USER-001](../../09-tasks/backend/task-user-001-expor-consulta-de-usuario-para-a-auth-api.md); revogação na [TASK-AUTH-031](../../09-tasks/backend/task-auth-031-expor-revogacao-imediata-por-usuario.md); perfis na TASK-USER-004 |
| Estrutura Organizacional | Validar propriedade, setor e cargo do vínculo oficial e fornecer vínculos e contagens | Fornecimento na [TASK-USER-003](../../09-tasks/backend/task-user-003-consulta-de-vinculos-e-contagens.md); contrato de Estrutura Organizacional publicado |
| Arquivos | Guardar os documentos do usuário | Contrato em elaboração na [TASK-DOC-033](../../09-tasks/documentacao/task-doc-033-elaborar-contrato-openapi-de-arquivos.md) |
| Contrato público do módulo | Expor as operações aos clientes e aos serviços | Inexistente; elaborado pela [TASK-DOC-030](../../09-tasks/documentacao/task-doc-030-elaborar-contrato-openapi-de-usuarios.md) e completado pela [TASK-DOC-031](../../09-tasks/documentacao/task-doc-031-registrar-papeis-e-permissoes-no-contrato-de-estrutura.md) e pela [TASK-DOC-039](../../09-tasks/documentacao/task-doc-039-completar-contrato-de-usuarios-para-as-features.md) |

No ambiente local, a Auth API consome o Serviço de Usuários pelo mock de dependência do [ADR-021 — Mocks de dependências entre serviços](../../02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md), conforme a [TASK-AUTH-029](../../09-tasks/backend/task-auth-029-consumir-servico-de-usuarios-por-mock.md).

## Documentos relacionados

As referências abaixo afetam o módulo e não aparecem em nenhuma outra seção deste documento:

- [Mapa do Módulo — Gestão de Cadastros, Acessos e Arquivos](../../05-experiencia-do-usuario/sitemap/mapa-do-modulo-gestao-de-cadastros-acessos-e-arquivos.md), seções 6.2 e 6.5 (em revisão)
- [Modelo de Dados Conceitual Inicial](../../02-arquitetura/diagramas/modelo-de-dados-conceitual-inicial.md) (em revisão)
- [Matriz de permissões de Estrutura Organizacional](../estrutura-organizacional/matriz-de-permissoes.md) (em revisão)
- [ADR-005 — Ciclo de vida dos tokens e sessões](../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md)

## Pendências

> **PENDENTE:** definir como o RH solicita os dados cadastrais ao candidato, as situações do pré-cadastro e se ele indica propriedade, setor e cargo.

> **PENDENTE:** definir os dados cadastrais completos e quais são obrigatórios, a validação do CPF e quem pode vê-lo, conforme a LGPD.

> **PENDENTE:** definir o link de acesso: canal de envio, acesso temporário, primeiro acesso e o módulo dono, já que a credencial pertence à Auth API.

> **PENDENTE:** definir a lista restritiva e o catálogo de motivos de inativação; nenhuma fonte trata do tema.

> **PENDENTE:** decidir se a transferência tem aceite pelo destino, como preveem as regras de Estrutura Organizacional, ou se é imediata.

> **PENDENTE:** definir a lista de documentos, os tipos e o tamanho. Item `INV-001` do [Inventário de anotações da TASK-DOC-027](../../09-tasks/documentacao/inventario-task-doc-027.md).

> **PENDENTE:** definir se o histórico exibido é a trilha de auditoria do ADR-008 ou um registro próprio do módulo. É o conflito C7 do inventário da TASK-DOC-032.

> **PENDENTE:** o Serviço de Usuários ainda não existe no repositório de backend, e as Tasks não informam o repositório.
