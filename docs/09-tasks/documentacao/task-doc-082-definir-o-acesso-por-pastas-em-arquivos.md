---
tipo: task
status: aprovado
identificador: TASK-DOC-082
modulo:
  - arquivos
  - usuarios
area: documentacao
atualizado_em: 2026-10-28
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-28
tags:
  - tipo/task
  - status/aprovado
  - area/documentacao
  - modulo/arquivos
  - modulo/usuarios
---

# TASK-DOC-082 — Definir o acesso por pastas em Arquivos

## Objetivo

Registrar no acervo o modelo de acesso por pastas de Arquivos, decidido por Eduardo Kipper em 2026-10-28, e resolver as questões que ainda faltam para que ele possa ser implementado.

## Contexto

Categoria: documentação. Módulos: Arquivos e Usuários. Origem: [TASK-DOC-051 — Finalizar a Matriz de permissões da Estrutura Organizacional](../../09-tasks/documentacao/task-doc-051-finalizar-a-matriz-de-permissoes-da-estrutura-organizacional.md), na elaboração da Matriz de Permissões — Arquivos.

Decisões de Eduardo Kipper de 2026-10-28:

| Tema | Decisão |
| --- | --- |
| Camadas | Duas camadas: a permissão `files.*` do perfil diz o que a pessoa pode fazer; o acesso à pasta diz onde. Só age quem tem as duas. O vocabulário de escopo do ADR-007 não muda. |
| Escopo das permissões `files.*` | Nenhum. O onde é decidido pela pasta. |
| Quem cria pastas | Quem tem `files.files.create`. |
| Unidade dona | A pasta criada em um hotel é da propriedade; a criada na sede é do setor de quem a cria. |
| Responsáveis da unidade | No hotel, os responsáveis da propriedade acessam todas as pastas dela. Na sede, os responsáveis do setor acessam todas as pastas e subpastas do setor; outro setor, como o RH, não acessa as pastas do Financeiro. O responsável da propriedade-sede não acessa as pastas dos setores. |
| Gestão do acesso | Os responsáveis da unidade dona concedem e retiram o acesso às pastas dela. |
| A quem se concede | Por perfil e por unidade (setor ou propriedade), como regra. Acesso individual só como exceção, concedido por um responsável, com motivo e data de validade obrigatórios; vence sozinho. |
| Níveis | Um só: quem acessa a pasta faz o que as permissões `files.*` do perfil permitem. |
| Subpastas | Existem; o acesso não é herdado. |
| Diretoria | Uma permissão própria dá acesso às pastas de todos os setores e propriedades. Ela não entra no acesso implícito do `admin`. |
| Admin | Não acessa o conteúdo das pastas. Para manutenção, usa o acesso de emergência: informa o motivo, o acesso abre na hora, vale por um prazo fixo do sistema, os responsáveis da unidade são avisados, e tudo fica na auditoria. |
| Arquivos de recursos | Arquivos vinculados a um recurso, como a foto da propriedade ou do usuário, ficam fora das pastas e seguem a autorização do serviço dono do recurso. |

Os critérios de LGPD considerados foram necessidade e minimização, segurança e prevenção, e responsabilização (Lei 13.709/2018, art. 6º, incisos III, VII, VIII e X, art. 37 e art. 46). A análise não substitui a validação do Encarregado de dados.

Conflitos com documentos aprovados:

- a [FEAT-ARQ-005 — Permissões de visualização de pastas e arquivos](../../03-modulos/arquivos/features/feat-arq-005-permissoes-de-visualizacao.md) registra a decisão de Eduardo Kipper de 2026-10-03 de que "permissões são concedidas apenas pelo perfil (...); cargo não concede permissão". O acesso à pasta passa a ser concedido também a uma unidade e, como exceção, a um usuário;
- o [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](../../02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md) diz que o `admin` recebe "todas as permissões registradas, (...) inclusive as registradas depois", o que inclui a permissão da Diretoria e, hoje, o acesso a todo o conteúdo.

## Repositório e branch

- **Repositório:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `docs/task-doc-082-acesso-por-pastas-em-arquivos`
- **Branch base:** `main`
- **Responsável:** PENDENTE

## Escopo

- Propor um ADR, com status `Proposto`, para o modelo de acesso por pastas em duas camadas, com o acesso de emergência;
- propor nova versão do ADR-030, retirando do acesso implícito do `admin` o conteúdo das pastas e a permissão da Diretoria;
- avaliar com o responsável pelo [ADR-008 — Retenção e integridade da auditoria](../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md) se o acesso de emergência e a concessão de acesso individual exigem categoria própria na auditoria;
- propor nova versão do [Contrato OpenAPI de Arquivos](../../04-contratos/openapi/arquivos.openapi.yaml), com pastas, unidade dona, concessão e retirada de acesso, acesso individual com validade, acesso de emergência e a permissão da Diretoria;
- propor novas versões da [FEAT-ARQ-004 — Organização em pastas e etiquetas](../../03-modulos/arquivos/features/feat-arq-004-organizacao-em-pastas-e-etiquetas.md) e da FEAT-ARQ-005, resolvendo as pendências cobertas pelas decisões acima e o conflito com a decisão de 2026-10-03;
- atualizar a Matriz de Permissões — Arquivos com o acesso por pastas e as permissões novas;
- levar à UX a especificação das telas de acesso à pasta, de acesso individual e de acesso de emergência, na [Especificação de UX/UI — Arquivos](../../05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-arquivos.md).

Os documentos `aprovado` recebem nova versão em `rascunhos/`, no caminho espelhado, para aprovação do autor.

## Fora do escopo

- A definição dos responsáveis de propriedade e de setor (vários responsáveis e responsável de setor), na TASK-DOC-083;
- os escopos das demais permissões, na TASK-DOC-081;
- a implementação no `files-api` e no aplicativo;
- as pendências da FEAT-ARQ-004 sobre etiquetas e sobre cópia de arquivos.

## Regras e referências

- [ADR-003 — Armazenamento de arquivos no Amazon S3](../../02-arquitetura/adrs/ADR-003-armazenamento-de-arquivos-no-amazon-s3.md), que dá ao Serviço de Arquivos a guarda das permissões;
- [ADR-007 — Modelo de autorização](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md);
- ADR-008 e ADR-030;
- [ADR-019 — Respostas e erros de autorização](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md);
- FEAT-ARQ-004 e FEAT-ARQ-005;
- a Matriz de Permissões — Arquivos, criada na TASK-DOC-051.

## Dependências

- TASK-DOC-051, com a Matriz de Permissões — Arquivos promovida;
- TASK-DOC-083, que define quem são os responsáveis da unidade;
- decisão de UX sobre as telas de acesso.

## Critérios de aceite

- [ ] Um ADR com status `Proposto` descreve as duas camadas, a unidade dona, os responsáveis, o acesso individual e o acesso de emergência, e foi submetido ao autor.
- [ ] A nova versão do ADR-030 retira do acesso implícito do `admin` o conteúdo das pastas e a permissão da Diretoria.
- [ ] A nova versão do contrato de Arquivos tem as operações de pastas e de acesso, com a permissão e os erros de cada uma.
- [ ] As novas versões da FEAT-ARQ-004 e da FEAT-ARQ-005 não contradizem as decisões de 2026-10-28, e o conflito com a decisão de 2026-10-03 está registrado como resolvido por quem decidiu.
- [ ] A Matriz de Permissões — Arquivos lista as permissões novas, com o que permitem, as operações e os escopos aceitos, e não tem mais o `PENDENTE` da seção 3.
- [ ] As quatro pendências abaixo estão resolvidas, com quem decidiu e a data.
- [ ] Os campos de aprovação dos documentos alterados não foram preenchidos pela IA.

## Pendências

> **PENDENTE:** definir o valor do prazo fixo do acesso de emergência do `admin`. Decidir com Eduardo Kipper nesta Task.

> **PENDENTE:** definir se um arquivo pode ter acesso diferente da pasta em que está, como sugere o objetivo da FEAT-ARQ-005 ("cada pasta e cada arquivo"). Decidir com Eduardo Kipper nesta Task.

> **PENDENTE:** definir o que acontece com os arquivos e as subpastas quando uma pasta é excluída, pendência também da FEAT-ARQ-004. Decidir com Eduardo Kipper nesta Task.

> **PENDENTE:** definir o código da permissão da Diretoria, proposto como `files.folders.readAll`, e se as futuras ações sobre arquivos, como excluir, terão permissões próprias. Decidir com Eduardo Kipper nesta Task.
