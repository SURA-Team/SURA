---
tipo: overview
aliases:
  - Arquivos
  - Overview de Arquivos
status: aprovado
modulo: arquivos
area: produto
atualizado_em: 2026-12-09
tags:
  - tipo/overview
  - status/aprovado
  - modulo/arquivos
  - area/produto
---

# Arquivos

## Objetivo

O módulo de Arquivos guarda, verifica e entrega os arquivos usados no SURA, como fotos de propriedades e documentos de usuários. Ele concentra a segurança, o armazenamento e o ciclo de vida dos arquivos num único serviço, reutilizado pelos demais módulos, que guardam apenas o identificador do arquivo.

As decisões aprovadas cobrem a foto da propriedade. Os demais usos, como documentos pessoais, admissionais e contratos, ainda dependem de definição.

## Limites e responsabilidades

### Responsabilidades do módulo

- guardar os metadados, os vínculos e as permissões dos arquivos no banco do Serviço de Arquivos, e o conteúdo em armazenamento privado, conforme o [ADR-003 — Armazenamento de arquivos em buckets privados](../../02-arquitetura/adrs/ADR-003-armazenamento-de-arquivos-em-buckets-privados.md);
- receber arquivos pelo envio em duas etapas, com o conteúdo enviado direto ao armazenamento, conforme o [ADR-015 — Fotos pelo Serviço de Arquivos](../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md);
- manter o arquivo em quarentena até verificar o conteúdo real, os limites e a ausência de código malicioso, conforme o [ADR-023 — Verificação de conteúdo e antimalware dos arquivos](../../02-arquitetura/adrs/ADR-023-verificacao-de-conteudo-e-antimalware.md);
- emitir acessos temporários de leitura, com validade de 15 minutos, conforme o ADR-015;
- remover arquivos órfãos, conforme o ADR-015: a foto e o anexo sem vínculo há mais de 24 horas e, da biblioteca, só o registro cujo conteúdo nunca chegou;
- autorizar o acesso a cada arquivo, conforme o ADR-003;
- emitir eventos de auditoria, inclusive o evento de segurança na reprovação antimalware, conforme o [ADR-008 — Retenção e integridade da auditoria](../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md).

### Fora dos limites do módulo

- os dados da entidade que usa o arquivo, como a propriedade que recebe a foto, responsabilidade de Estrutura Organizacional, e o usuário dono dos documentos, responsabilidade do módulo de Usuários. Essas entidades guardam apenas o identificador do arquivo, conforme o ADR-015;
- escolher o serviço de varredura antimalware, tratado na [TASK-INFRA-006](../../09-tasks/infraestrutura/task-infra-006-definir-o-servico-de-varredura-antimalware.md);
- provisionar os buckets, tratado na [TASK-INFRA-010](../../09-tasks/infraestrutura/task-infra-010-provisionar-buckets-de-arquivos.md).

## Conceitos principais

| Conceito | Uso no módulo | Fonte ou pendência |
| --- | --- | --- |
| Arquivo | Conteúdo guardado em armazenamento privado, com metadados no banco do serviço | ADR-003 |
| `fileId` | Identificador do arquivo, guardado pela entidade que o usa | ADR-015 |
| URL assinada | Acesso temporário para enviar ou ler o conteúdo sem passar pelos serviços | ADR-003 e ADR-015 |
| Vínculo | Ligação do arquivo com o registro que o usa; arquivo sem vínculo é órfão | ADR-015 |
| Quarentena | Situação do arquivo enviado e ainda não verificado; sem acesso de leitura | ADR-023 |
| Situação do arquivo | Em verificação, liberado ou removido | ADR-023 |
| Detalhes do arquivo | Nome, tipo, categoria, responsável pelo envio, data e permissão de visualização | Mapa do Módulo (em revisão); obrigatoriedade `PENDENTE` |
| Categoria, pasta e etiqueta | Formas de organizar os arquivos | `PENDENTE`: o Mapa prevê categorias fixas; a lista de 2026-10-02 prevê pastas e etiquetas |

## Funcionalidades

O módulo não tem requisitos funcionais próprios. As funcionalidades vêm da lista informada pelo Tech Lead e pelo papel de PO em 2026-10-02, organizada no [Inventário de funcionalidades — Gestão de Cadastros, Acessos e Arquivos](../../01-produto/visao-e-estrategia/inventario-de-funcionalidades-de-cadastros-acessos-e-arquivos.md), produzido pela [TASK-DOC-032](../../09-tasks/documentacao/task-doc-032-definir-funcionalidades-de-usuarios-estrutura-e-arquivos.md). O recorte do MVP é o registrado nesse inventário.

| Grupo | Funcionalidades | Recorte |
| --- | --- | --- |
| Envio e verificação | Anexar arquivo com detalhes, com envio em duas etapas (ADR-015) e quarentena (ADR-023) | MVP |
| Consulta | Pré-visualizar e buscar arquivos com filtros | MVP |
| Manutenção | Alterar e excluir arquivos e consultar o histórico | Posterior |
| Organização | Pastas, etiquetas e mover, copiar e colar | Posterior |
| Acesso | Permissões de visualização de pastas e arquivos | Posterior |

A busca é feita dentro de cada módulo, conforme o recorte do MVP feito pelo papel de PO em 2026-10-02. A busca global entre módulos não faz parte do MVP e está registrada como proposta no [Discovery de busca global entre módulos](../../01-produto/discovery-e-pesquisas/discovery-de-busca-global-entre-modulos.md).

### Feature Specs

| Feature | Situação da implementação | Documento |
| --- | --- | --- |
| Envio de arquivo com detalhes | Não implementada; envio e quarentena na [TASK-ARQ-001](../../09-tasks/backend/task-arq-001-servico-de-arquivos-envio-e-ciclo-de-vida.md) e na [TASK-ARQ-002](../../09-tasks/backend/task-arq-002-quarentena-e-verificacao-de-conteudo.md); detalhes na [TASK-ARQ-003](../../09-tasks/backend/task-arq-003-registrar-detalhes-e-liberar-pre-visualizacao.md) | [FEAT-ARQ-001](features/feat-arq-001-envio-de-arquivo.md) |
| Pré-visualização de arquivo | Não implementada; prevista na [TASK-ARQ-003](../../09-tasks/backend/task-arq-003-registrar-detalhes-e-liberar-pre-visualizacao.md) | [FEAT-ARQ-002](features/feat-arq-002-pre-visualizacao-de-arquivo.md) |
| Alteração e exclusão de arquivo | Fora do MVP | [FEAT-ARQ-003](features/feat-arq-003-alteracao-e-exclusao-de-arquivo.md) |
| Organização em pastas e etiquetas | Fora do MVP | [FEAT-ARQ-004](features/feat-arq-004-organizacao-em-pastas-e-etiquetas.md) |
| Permissões de visualização de pastas e arquivos | Fora do MVP | [FEAT-ARQ-005](features/feat-arq-005-permissoes-de-visualizacao.md) |
| Histórico do arquivo | Fora do MVP | [FEAT-ARQ-006](features/feat-arq-006-historico-do-arquivo.md) |
| Busca de arquivos | Não implementada; prevista na [TASK-ARQ-004](../../09-tasks/backend/task-arq-004-implementar-busca-de-arquivos.md) | [FEAT-ARQ-007](features/feat-arq-007-busca-de-arquivos.md) |

## Integrações

| Dependência | Finalidade | Situação |
| --- | --- | --- |
| Estrutura Organizacional | Usar a foto da propriedade pelo `fileId` e resolver a URL de leitura | Vínculo na [TASK-ORG-001](../../09-tasks/backend/task-org-001-foto-da-propriedade-por-filed.md) |
| Módulo de Usuários | Usar os documentos do usuário pelo `fileId` | Cadastro com documentos previsto na [TASK-USER-005](../../09-tasks/backend/task-user-005-implementar-cadastro-de-usuario.md); tipos de documento `PENDENTE` |
| Armazenamento de objetos | Guardar o conteúdo em buckets privados | Buckets na TASK-INFRA-010 |
| Serviço de varredura antimalware | Verificar o conteúdo na quarentena | Escolha na TASK-INFRA-006 |
| Autenticação e Acessos | Verificar as permissões de cada operação pela Auth API | Resolução de permissões na [TASK-AUTH-018](../../09-tasks/backend/task-auth-018-resolucao-de-permissoes-com-cache-e-fail-closed.md) |
| Contrato público do módulo | Expor as operações aos clientes e aos serviços | Inexistente; elaborado pela [TASK-DOC-033](../../09-tasks/documentacao/task-doc-033-elaborar-contrato-openapi-de-arquivos.md) e completado pela [TASK-DOC-040](../../09-tasks/documentacao/task-doc-040-completar-contrato-de-arquivos-para-as-features.md) |

No ambiente local, o armazenamento e a varredura podem usar mock, conforme o [ADR-021 — Mocks de dependências entre serviços](../../02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md).

## Documentos relacionados

As referências abaixo afetam o módulo e não aparecem em nenhuma outra seção deste documento:

- [Mapa do Módulo — Gestão de Cadastros, Acessos e Arquivos](../../05-experiencia-do-usuario/sitemap/mapa-do-modulo-gestao-de-cadastros-acessos-e-arquivos.md), seções 6.3 e 9.4 (em revisão)
- [Modelo de Dados Conceitual Inicial](../../02-arquitetura/diagramas/modelo-de-dados-conceitual-inicial.md) (em revisão)
- [HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md), seção 6.2
- [ADR-001 — Persistência por microsserviço](../../02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md)

## Pendências

> **PENDENTE:** definir tipos, tamanhos e retenção para usos de arquivo além de fotos. Item `INV-001` do [Inventário de anotações da TASK-DOC-027](../../09-tasks/documentacao/inventario-task-doc-027.md).

> **PENDENTE:** decidir como pastas e etiquetas se relacionam com as categorias fixas do Mapa do Módulo e com o vínculo do arquivo. A decisão pode afetar o ADR-003, que associa a política de armazenamento à categoria. É o conflito C5 do inventário da TASK-DOC-032.

> **PENDENTE:** definir como restringir a visualização de uma pasta ou de um arquivo específico, já que as permissões são concedidas apenas pelo perfil, com permissão e escopo, conforme decisão do Tech Lead de 2026-10-03. O escopo do [ADR-007](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md) tem cinco valores fixos, `self`, `team`, `sector`, `property` e `managementChain`, e não prevê restrição por pasta ou por arquivo; acrescentar um valor exige alteração de contrato e novo ADR.

> **PENDENTE:** definir quem visualiza cada arquivo enquanto as permissões por pasta, fora do MVP, não existem.

> **PENDENTE:** confirmar com Produto se o Serviço de Arquivos é um serviço compartilhado do SURA, como trata o ADR-003, ou parte da área Gestão de Cadastros, Acessos e Arquivos, como trata o Mapa do Módulo.

> **PENDENTE:** definir se o histórico exibido é a trilha de auditoria do ADR-008 ou um registro próprio do módulo. É o conflito C7 do inventário da TASK-DOC-032.

> **PENDENTE:** o Serviço de Arquivos ainda não existe no repositório de backend, e as Tasks não informam o repositório.
