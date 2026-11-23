---
tipo: overview
aliases:
  - Usuários
  - Overview de Usuários
status: aprovado
modulo: usuarios
area: produto
atualizado_em: 2026-11-17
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

- registrar o convite de funcionário, com vínculo oficial e data de admissão, e o autocadastro feito pelo próprio funcionário, com dados pessoais e documentos opcionais, sem participação do RH, conforme a decisão de Eduardo Kipper de 2026-10-06;
- solicitar à Auth API a emissão e a revogação da senha temporária do convite e enviar o e-mail com o link de download do aplicativo, conforme o [ADR-026 — Convite e credencial temporária](../../02-arquitetura/adrs/ADR-026-convite-e-credencial-temporaria.md);
- consultar o endereço pelo CEP no ViaCEP, conforme o [ADR-027 — Consulta de endereço por CEP com ViaCEP](../../02-arquitetura/adrs/ADR-027-consulta-de-endereco-por-cep-com-viacep.md);
- manter o e-mail e a situação do usuário, consultados pela Auth API no login e na renovação, conforme o [ADR-025 — Dados de usuário na autenticação](../../02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md);
- transferir e inativar colaboradores, conforme o [ADR-016 — Mutações de colaboradores no Serviço de Usuários](../../02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md). A inativação só é concluída depois que a Auth API confirma a revogação das sessões, conforme o ADR-025;
- fornecer a Estrutura Organizacional os vínculos e as contagens de colaboradores, conforme o ADR-016;
- manter, no braço de Perfis e Permissões, os perfis de acesso, os vínculos entre perfil e permissão e os vínculos entre usuário e perfil, conforme o [ADR-007 — Modelo de autorização](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md);
- emitir eventos de auditoria das alterações de cadastro, conforme o [ADR-008 — Retenção e integridade da auditoria](../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md).

### Fora dos limites do módulo

- guardar e verificar a credencial do usuário, responsabilidade de Autenticação e Acessos, conforme o ADR-025;
- gerar e enviar a senha temporária do convite, responsabilidade de Autenticação e Acessos, conforme o ADR-026;
- propriedades, setores, cargos, responsáveis e hierarquia, responsabilidade de Estrutura Organizacional;
- resolver a cadeia de gestão (`managementChain`), responsabilidade de Estrutura Organizacional, conforme o ADR-007;
- definir as permissões de cada módulo: cada serviço declara e registra as próprias, conforme a revisão de 2026-10-02 do ADR-007;
- guardar os documentos do usuário, responsabilidade do módulo de Arquivos, conforme o [ADR-015 — Fotos pelo Serviço de Arquivos](../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md).

## Conceitos principais

| Conceito | Uso no módulo | Fonte ou pendência |
| --- | --- | --- |
| Usuário | Pessoa cadastrada no SURA, com dados cadastrais e situação | ADR-025 |
| Situação | Condição que permite ou impede o acesso | ADR-025; `RN-AUTH-01` e `RN-AUTH-03`. Convidado, cadastro pendente, ativo, convite expirado e convite cancelado vêm da decisão de Eduardo Kipper de 2026-10-06 e da [FEAT-USER-012](features/feat-user-012-convite-de-funcionario.md); inativo e bloqueado vêm do Mapa do Módulo (em revisão) |
| Convite | Registro do novo funcionário feito por quem tem a permissão de convite, com e-mail, propriedade, setor, cargo e data de admissão, sem aprovação | Decisão de Eduardo Kipper de 2026-10-06; [FEAT-USER-012](features/feat-user-012-convite-de-funcionario.md). Substitui o pré-cadastro da FEAT-USER-001, obsoleta |
| Autocadastro | Dados pessoais informados pelo próprio funcionário depois do primeiro acesso: nome, sobrenome, CPF, telefone, endereço e foto opcional | Decisão de Eduardo Kipper de 2026-10-06; [FEAT-USER-013](features/feat-user-013-autocadastro-no-primeiro-acesso.md) |
| Data de admissão | Data de contratação informada no convite, de 01/01/2000 até hoje; só registrada, sem definir o início do vínculo | Decisão de Eduardo Kipper de 2026-10-06; FEAT-USER-012 |
| Vínculo oficial | Uma propriedade, um setor e um cargo, sempre completos e compatíveis. Cada usuário tem um único vínculo oficial ativo; os anteriores ficam encerrados no histórico, e responsabilidades ou atuação eventual em outra propriedade não criam vínculo | `RN-USER-01` a `RN-USER-14` das [Regras de negócio de Estrutura Organizacional](../estrutura-organizacional/regras-de-negocio.md) (em revisão). Cardinalidade: decisão [DOC-069](https://suricatotask.lovable.app/decisoes), pergunta q4, do Tech Lead, confirmada em 2026-11-06 na aba Decisões do Suricato e registrada na [TASK-DOC-069](../../09-tasks/documentacao/task-doc-069-decidir-a-transferencia-em-lote-e-o-vinculo-do-colaborador.md). A decisão confirma o `officialLink` único do [Contrato OpenAPI — Usuários](../../04-contratos/openapi/usuarios.openapi.yaml) e a [FEAT-USER-005](features/feat-user-005-transferencia-de-usuario.md), aprovados, e o `users-api`, em que `user_official_links` tem chave primária `user_id`; os "múltiplos vínculos" do Modelo de Dados Conceitual Inicial (em revisão) não têm fonte aprovada e são revistos na TASK-DOC-049 |
| Gestor | Derivado da estrutura organizacional, e não cadastrado | `RN-ORG-113` (em revisão) |
| Perfil de acesso (`role`) | Conjunto de permissões atribuído ao usuário; sem limite de quantidade, com `admin` garantido | ADR-007 e [ADR-013 — Identidade e papéis na autenticação](../../02-arquitetura/adrs/ADR-013-identidade-e-papeis-na-autenticacao.md) |
| Permissão e escopo | Ação permitida, irrestrita ou condicional a `self`, `team`, `sector`, `property` ou `managementChain` | ADR-007 |
| Lista restritiva | Impedimento aplicado conforme o motivo da inativação | `PENDENTE`: nenhuma fonte define a lista |

## Funcionalidades

O módulo não tem requisitos funcionais próprios. As funcionalidades vêm da lista informada por Eduardo Kipper e Bianca Volpato em 2026-10-02, organizada no [Inventário de funcionalidades — Gestão de Cadastros, Acessos e Arquivos](../../01-produto/visao-e-estrategia/inventario-de-funcionalidades-de-cadastros-acessos-e-arquivos.md), produzido pela [TASK-DOC-032](../../09-tasks/documentacao/task-doc-032-definir-funcionalidades-de-usuarios-estrutura-e-arquivos.md). O recorte do MVP é o registrado nesse inventário.

| Grupo | Funcionalidades | Recorte |
| --- | --- | --- |
| Cadastro | Convidar funcionário, primeiro acesso e autocadastro | MVP |
| Cadastro | Editar os dados do próprio perfil e anexar documentos | MVP |
| Consulta | Listar, detalhar e buscar usuários | MVP |
| Manutenção | Inativar com motivo e lista restritiva | MVP |
| Manutenção | Reativar usuário inativo com novo vínculo (DOC-072) | MVP |
| Manutenção | Editar dados de outro usuário (fora do MVP pela DOC-072), transferir, inativar pela propriedade e histórico | Posterior |
| Perfis e Permissões | Criar, listar, detalhar e buscar perfis, vincular permissões ao perfil, vincular perfil ao usuário e histórico do perfil | Posterior |

A busca é feita dentro de cada módulo, conforme o recorte do MVP feito por Bianca Volpato em 2026-10-02. A busca global entre módulos não faz parte do MVP e está registrada como proposta no [Discovery de busca global entre módulos](../../01-produto/discovery-e-pesquisas/discovery-de-busca-global-entre-modulos.md).

### Feature Specs

| Feature | Situação da implementação | Documento |
| --- | --- | --- |
| ~~Pré-cadastro de usuário~~ | Obsoleta em 2026-10-06; substituída pela FEAT-USER-012 | [FEAT-USER-001](features/feat-user-001-pre-cadastro-de-usuario.md) |
| ~~Cadastro de usuário com documentos~~ | Obsoleta em 2026-10-06; substituída pela FEAT-USER-012, pela FEAT-USER-013 e pela FEAT-USER-014. A [TASK-USER-005](../../09-tasks/backend/task-user-005-implementar-cadastro-de-usuario.md) foi revista na subtask 041.7 da TASK-DOC-041 | [FEAT-USER-002](features/feat-user-002-cadastro-de-usuario-com-documentos.md) |
| ~~Link de acesso para o novo usuário~~ | Obsoleta em 2026-10-06; substituída pela FEAT-USER-012 e pela [FEAT-AUTH-009](../autenticacao-e-acessos/features/feat-auth-009-primeiro-acesso-com-senha-temporaria.md) | [FEAT-USER-003](features/feat-user-003-link-de-acesso.md) |
| Consulta e edição de usuários | Não implementada; listagem e detalhe previstos na [TASK-USER-006](../../09-tasks/backend/task-user-006-implementar-listagem-detalhe-e-busca-de-usuarios.md) | [FEAT-USER-004](features/feat-user-004-consulta-e-edicao-de-usuarios.md) |
| Transferência de usuário | Fora do MVP | [FEAT-USER-005](features/feat-user-005-transferencia-de-usuario.md) |
| Inativação de usuário com motivo e lista restritiva | Não implementada; inativação na [TASK-USER-002](../../09-tasks/backend/task-user-002-inativar-usuario-com-revogacao-imediata.md) e motivo na [TASK-USER-007](../../09-tasks/backend/task-user-007-registrar-motivo-na-inativacao.md) | [FEAT-USER-006](features/feat-user-006-inativacao-de-usuario.md) |
| Histórico de usuários e perfis | Fora do MVP | [FEAT-USER-007](features/feat-user-007-historico-de-usuarios-e-perfis.md) |
| Busca de usuários e perfis | Não implementada; busca de usuários na [TASK-USER-006](../../09-tasks/backend/task-user-006-implementar-listagem-detalhe-e-busca-de-usuarios.md) | [FEAT-USER-008](features/feat-user-008-busca-de-usuarios-e-perfis.md) |
| Gestão de perfis de acesso | Fora do MVP; base técnica na [TASK-USER-004](../../09-tasks/backend/task-user-004-manter-perfis-e-expor-a-auth-api.md) | [FEAT-USER-009](features/feat-user-009-gestao-de-perfis.md) |
| Vínculo de permissões ao perfil | Fora do MVP | [FEAT-USER-010](features/feat-user-010-vinculo-de-permissoes-ao-perfil.md) |
| Vínculo de perfil ao usuário | Fora do MVP | [FEAT-USER-011](features/feat-user-011-vinculo-de-perfil-ao-usuario.md) |
| Convite de funcionário | Não implementada | [FEAT-USER-012](features/feat-user-012-convite-de-funcionario.md) |
| Autocadastro no primeiro acesso | Não implementada | [FEAT-USER-013](features/feat-user-013-autocadastro-no-primeiro-acesso.md) |
| Dados do próprio perfil | Não implementada | [FEAT-USER-014](features/feat-user-014-dados-do-proprio-perfil.md) |
| Reativação de usuário | Não implementada; backend na [TASK-USER-031](../../09-tasks/backend/task-user-031-edicao-e-reativacao-de-usuario.md) | [FEAT-USER-015](features/feat-user-015-reativacao-de-usuario.md) |

## Integrações

| Dependência | Finalidade | Situação |
| --- | --- | --- |
| Autenticação e Acessos | Fornecer e-mail e situação à Auth API, solicitar a revogação na inativação e fornecer perfis e permissões | Consultas na [TASK-USER-001](../../09-tasks/backend/task-user-001-expor-consulta-de-usuario-para-a-auth-api.md); as consultas por e-mail e por identificador ainda não constam do Contrato OpenAPI — Usuários e têm contrato de rascunho na TASK-AUTH-029; revogação publicada no [Contrato OpenAPI — Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml) pela [TASK-AUTH-031](../../09-tasks/backend/task-auth-031-expor-revogacao-imediata-por-usuario.md); perfis e autorização publicados no [Contrato OpenAPI — Usuários](../../04-contratos/openapi/usuarios.openapi.yaml) e implementados na TASK-USER-004 |
| Estrutura Organizacional | Validar propriedade, setor e cargo do vínculo oficial e fornecer vínculos e contagens | Fornecimento na [TASK-USER-003](../../09-tasks/backend/task-user-003-consulta-de-vinculos-e-contagens.md); contrato de Estrutura Organizacional publicado |
| Autenticação e Acessos — credencial temporária | Emitir e revogar a senha temporária do convite | Definido no [ADR-026](../../02-arquitetura/adrs/ADR-026-convite-e-credencial-temporaria.md); contrato tratado na subtask 041.3 da TASK-DOC-041 |
| ViaCEP | Preencher o endereço pelo CEP no autocadastro e no perfil | Definido no [ADR-027](../../02-arquitetura/adrs/ADR-027-consulta-de-endereco-por-cep-com-viacep.md) |
| Arquivos | Guardar os documentos e a foto de perfil do usuário | Contrato publicado no [Contrato OpenAPI — Arquivos](../../04-contratos/openapi/arquivos.openapi.yaml), elaborado pela [TASK-DOC-033](../../09-tasks/documentacao/task-doc-033-elaborar-contrato-openapi-de-arquivos.md) e completado pela [TASK-DOC-040](../../09-tasks/documentacao/task-doc-040-completar-contrato-de-arquivos-para-as-features.md) |
| Contrato público do módulo | Expor as operações aos clientes e aos serviços | Publicado no Contrato OpenAPI — Usuários, elaborado pela [TASK-DOC-030](../../09-tasks/documentacao/task-doc-030-elaborar-contrato-openapi-de-usuarios.md) e completado pela [TASK-DOC-031](../../09-tasks/documentacao/task-doc-031-registrar-papeis-e-permissoes-no-contrato-de-estrutura.md), pela [TASK-DOC-039](../../09-tasks/documentacao/task-doc-039-completar-contrato-de-usuarios-para-as-features.md) e pela subtask 041.4 da TASK-DOC-041 |

No ambiente local, a Auth API consome o Serviço de Usuários pelo mock de dependência do [ADR-021 — Mocks de dependências entre serviços](../../02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md), conforme a [TASK-AUTH-029](../../09-tasks/backend/task-auth-029-consumir-servico-de-usuarios-por-mock.md).

## Documentos relacionados

As referências abaixo afetam o módulo e não aparecem em nenhuma outra seção deste documento:

- [Mapa do Módulo — Gestão de Cadastros, Acessos e Arquivos](../../05-experiencia-do-usuario/sitemap/mapa-do-modulo-gestao-de-cadastros-acessos-e-arquivos.md), seções 6.2 e 6.5 (em revisão)
- [Modelo de Dados Conceitual Inicial](../../02-arquitetura/diagramas/modelo-de-dados-conceitual-inicial.md) (em revisão)
- [Matriz de permissões de Estrutura Organizacional](../estrutura-organizacional/matriz-de-permissoes.md) (em revisão)
- [ADR-005 — Ciclo de vida dos tokens e sessões](../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md)

## Pendências

> **PENDENTE:** a reativação entra no MVP pela decisão DOC-072 ([ADR-034](../../02-arquitetura/adrs/ADR-034-edicao-de-usuario-por-terceiros-e-reativacao-no-mvp.md)), mas a situação de volta, o acesso, quem reativa, os perfis e a lista restritiva ainda dependem de decisão, conforme as pendências da [FEAT-USER-015](features/feat-user-015-reativacao-de-usuario.md).

> **PENDENTE:** as pendências de dados do autocadastro, como outro dado obrigatório, a validação do telefone e o aceite de termo pela LGPD, estão na [FEAT-USER-013](features/feat-user-013-autocadastro-no-primeiro-acesso.md).

> **PENDENTE:** definir a lista restritiva e o catálogo de motivos de inativação; nenhuma fonte trata do tema. É o conflito C6 do inventário da TASK-DOC-032.

A transferência é imediata, sem aceite e sem agendamento (`RN-USER-109`), pela pergunta q3 da [DOC-069](https://suricatotask.lovable.app/decisoes). As regras de aceite e de agendamento ficam como recorte posterior, por decisão do executor da TASK-DOC-069 de 2026-11-13, registrada na [FEAT-USER-005](features/feat-user-005-transferencia-de-usuario.md).

A transferência de vários colaboradores para um mesmo destino, prevista na pergunta q1 da DOC-069, usa N chamadas de `transferUser`, sem atomicidade entre elas, por decisão do executor da TASK-DOC-069 de 2026-11-13. As questões de tela da mesma transferência ficam com a UX/UI e estão na [FEAT-USER-005](features/feat-user-005-transferencia-de-usuario.md).

> **PENDENTE:** definir a lista de documentos, os tipos e o tamanho. Item `INV-001` do [Inventário de anotações da TASK-DOC-027](../../09-tasks/documentacao/inventario-task-doc-027.md).

> **PENDENTE:** definir se o histórico exibido é a trilha de auditoria do ADR-008 ou um registro próprio do módulo. É o conflito C7 do inventário da TASK-DOC-032.

> **PENDENTE:** definir como os usuários cadastrados no MVP recebem acesso, já que só existe o perfil `admin` e o vínculo de perfil ao usuário (`FEAT-USER-011`) ficou para depois. Pendência da seção 9 do inventário da TASK-DOC-032.

> **PENDENTE:** o Serviço de Usuários ainda não existe no repositório de backend, e as Tasks não informam o repositório.
