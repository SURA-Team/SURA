---
tipo: referencia
aliases:
  - Matriz de Permissões — Arquivos
status: aprovado
modulo: arquivos
area: produto
atualizado_em: 2026-12-09
tags:
  - tipo/referencia
  - status/aprovado
  - modulo/arquivos
  - area/produto
---

# Matriz de Permissões — Arquivos

**S.U.R.A. — Arquivos**

## Finalidade

Mapear as permissões declaradas pelo Serviço de Arquivos, o que cada uma autoriza e os escopos que aceita, para que seja possível saber, a partir do código de uma permissão, quais operações ela libera. A seção 5 registra os perfis que hoje possuem cada permissão.

As operações e as permissões são as do [Contrato OpenAPI de Arquivos](../../04-contratos/openapi/arquivos.openapi.yaml). Em caso de divergência, vale o contrato. A matriz segue o modelo da [Matriz de Permissões — Estrutura Organizacional](../../03-modulos/estrutura-organizacional/matriz-de-permissoes.md) e foi elaborada na [TASK-DOC-051 — Finalizar a Matriz de permissões da Estrutura Organizacional](../../09-tasks/documentacao/task-doc-051-finalizar-a-matriz-de-permissoes-da-estrutura-organizacional.md), por decisão do Tech Lead de 2026-10-28.

## 1. Como as permissões são concedidas

O servidor cria somente o perfil `admin` ao ser iniciado. Cabe ao administrador criar os demais perfis e atribuir a cada um as permissões correspondentes. Pode executar uma operação quem recebe a permissão que o contrato exige para ela, conforme o [ADR-007 — Modelo de autorização](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md).

Cada permissão concedida a um perfil é um par formado pelo código da permissão (`permission`) e por um escopo (`scope`). As permissões de Arquivos não aceitam escopo e só podem ser concedidas sem restrição.

> **Recorte do MVP:** por decisão do Tech Lead de 2026-10-22, registrada na seção "Recorte do MVP para perfis" da [TASK-ORG-018 — Implementar as telas de Vínculos](../../09-tasks/frontend/task-org-018-telas-de-vinculos.md), o único perfil do MVP é o `admin`.

## 2. Permissões de arquivos

| Permissão | O que permite | Operações | Escopos aceitos |
| --- | --- | --- | --- |
| `files.files.read` | Buscar arquivos, consultar o detalhe de um arquivo, listar os responsáveis pelo envio e obter o acesso temporário de leitura, um a um ou em lote; listar e consultar as pastas e ver quem acessa a pasta ou o arquivo. Nos arquivos e nas pastas, só onde a pessoa tem o acesso da seção 3. | `searchFiles`, `getFile`, `getFileUploaderOptions`, `getFilePreviewUrl` e `getFileReadUrls` (arquivos da biblioteca); `listFolders`, `getFolder`, `getFolderAccess` e `getFileAccess` | Nenhum |
| `files.files.create` | Criar o registro de um arquivo da biblioteca ou de uma foto, obter a URL assinada de escrita, pedir uma nova e confirmar o fim do envio; criar, renomear e excluir pasta vazia. Na pasta, só com o acesso da seção 3. | `createFile` (finalidades `general`, `profilePhoto` e `propertyPhoto`), `renewFileUploadUrl` e `completeFileUpload`; `createFolder`, `renameFolder` e `deleteFolder` | Nenhum |
| `files.chatAttachments.create` | Criar o registro de um anexo do Chat, obter a URL assinada de escrita, pedir uma nova e confirmar o fim do envio, sem acesso à biblioteca nem às pastas ([ADR-054](../../02-arquitetura/adrs/ADR-054-modelo-de-acesso-as-pastas-de-arquivos.md), item 4). | `createFile` (finalidade `chatAttachment`), `renewFileUploadUrl` e `completeFileUpload` | Nenhum |
| `files.folders.readAll` | Acessar as pastas de todas as unidades (Diretoria), com o que as demais permissões `files.*` do perfil permitem. Não dá a gestão do acesso. Fica fora do acesso implícito do `admin` ([ADR-054](../../02-arquitetura/adrs/ADR-054-modelo-de-acesso-as-pastas-de-arquivos.md), itens 4 e 5). | Todas as operações da seção 3 que exigem o acesso à pasta | Nenhum |

`getFileUploadPolicy` não exige permissão do catálogo, só o access token. Em `renewFileUploadUrl` e `completeFileUpload`, além da permissão da finalidade, só age quem criou o registro.

As permissões são registradas sem escopo, conforme a [TASK-ARQ-006 — Registrar o catálogo de permissões de Arquivos](../../09-tasks/backend/task-arq-006-registrar-catalogo-de-permissoes-de-arquivos.md). Por decisão do Tech Lead de 2026-10-28, na TASK-DOC-051, as permissões de Arquivos continuam sem escopo, o que resolve a pendência de escopos da TASK-ARQ-006.

## 3. Acesso por pastas

As permissões `files.*` dizem **o que** a pessoa pode fazer em Arquivos. **Onde** ela pode fazer, isto é, em quais pastas, será decidido por uma segunda camada de acesso, por pasta, fora do vocabulário de escopo do ADR-007. Só age sobre uma pasta quem tem a permissão e o acesso à pasta.

O modelo de acesso por pastas, as permissões novas (`files.folders.readAll` e `files.chatAttachments.create`) e o acesso de emergência do `admin` ao conteúdo das pastas estão no [ADR-054 — Modelo de acesso às pastas de Arquivos](../../02-arquitetura/adrs/ADR-054-modelo-de-acesso-as-pastas-de-arquivos.md). Quem acessa uma pasta está na operação `listFolders` do [Contrato OpenAPI de Arquivos](../../04-contratos/openapi/arquivos.openapi.yaml).

Estas operações não exigem permissão `files.*` própria, e sim um papel na pasta ([ADR-054](../../02-arquitetura/adrs/ADR-054-modelo-de-acesso-as-pastas-de-arquivos.md), itens 3 e 5):

- `createFolderGrant`, `deleteFolderGrant`, `setFileAccessMode`, `createFileGrant` e `deleteFileGrant`: ser responsável da unidade dona da pasta;
- `openFolderEmergencyAccess`: ter o perfil `admin`, além de `files.files.read`;
- `getFolderEmergencyAccess`: ser responsável da unidade dona da pasta ou quem abriu o acesso.

## 4. Operações sem permissão de usuário

Estas operações não exigem permissão do catálogo, porque o chamador é o serviço dono do recurso, que autoriza o próprio recurso antes de chamar, como `structures.properties.read` para a foto da propriedade:

- `issueFileReadUrl`, que emite a URL assinada de leitura para outro serviço;
- `linkFile` e `unlinkFile`, que vinculam e desvinculam o arquivo de um recurso de outro serviço.

Os arquivos vinculados a um recurso, como a foto da propriedade ou do usuário, ficam fora das pastas e seguem essa autorização do serviço dono, por decisão do Tech Lead de 2026-10-28, na TASK-DOC-051.

## 5. Perfis que possuem cada permissão

Hoje existe apenas o perfil `admin`, que possui todas as permissões sem escopo, exceto `files.folders.readAll`. Esta tabela será adaptada quando houver outros perfis cadastrados, com uma coluna para cada perfil.

| Permissão | `admin` |
| --- | --- |
| `files.files.read` | Sem escopo |
| `files.files.create` | Sem escopo |
| `files.chatAttachments.create` | Sem escopo |
| `files.folders.readAll` | Não tem: fica fora do acesso implícito do `admin` |

Nenhum perfil recebe `files.chatAttachments.create` automaticamente além do `admin`. O administrador a inclui nos perfis dos cargos em Vínculos → Perfis, e esta matriz recomenda incluí-la em todos os perfis, para que todo colaborador possa anexar no Chat ([ADR-054](../../02-arquitetura/adrs/ADR-054-modelo-de-acesso-as-pastas-de-arquivos.md), item 4).

## Referências

- [Contrato OpenAPI de Arquivos](../../04-contratos/openapi/arquivos.openapi.yaml)
- [ADR-007 — Modelo de autorização](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md)
- [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](../../02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md)
- [FEAT-ARQ-004 — Organização em pastas e etiquetas](../../03-modulos/arquivos/features/feat-arq-004-organizacao-em-pastas-e-etiquetas.md)
- [FEAT-ARQ-005 — Permissões de visualização de pastas e arquivos](../../03-modulos/arquivos/features/feat-arq-005-permissoes-de-visualizacao.md)
- [Overview do módulo de Arquivos](../../03-modulos/arquivos/README.md)
