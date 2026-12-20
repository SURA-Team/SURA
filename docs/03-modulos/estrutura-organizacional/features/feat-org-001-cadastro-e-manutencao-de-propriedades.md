---
tipo: feature
status: aprovado
identificador: FEAT-ORG-001
modulo: estrutura-organizacional
area: produto
atualizado_em: 2026-12-03
tags:
  - tipo/feature
  - status/aprovado
  - modulo/estrutura-organizacional
  - area/produto
---

# FEAT-ORG-001 — Cadastro e manutenção de propriedades

## Objetivo

Permitir cadastrar, consultar, editar, listar e inativar as propriedades da Rede Andrade, como hotéis e sede, incluindo a foto da propriedade.

## Atores

- Recursos Humanos e Administrador, que cadastram, editam e inativam.
- Demais perfis, que listam e consultam conforme o escopo da [Matriz de permissões de Estrutura Organizacional](../matriz-de-permissoes.md) (status: em revisão).
- Serviço de Arquivos, que guarda a foto, conforme o [ADR-015](../../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md).
- Serviço de Usuários, que informa a quantidade de colaboradores, conforme o [ADR-016](../../../02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md).

## Pré-condições

- O colaborador está autenticado e tem a permissão da ação.
- Para cadastrar com foto, a foto já foi enviada pela [FEAT-ARQ-001 — Envio de arquivo com detalhes](../../arquivos/features/feat-arq-001-envio-de-arquivo.md).

## Fluxo principal

Cadastrar:

1. O colaborador informa o tipo, o nome, o CNPJ, o endereço (CEP, UF, cidade e logradouro) e os responsáveis, de 1 a 5 com um principal, que são obrigatórios, e, se quiser, o telefone, o e-mail, as observações e a foto.
   - Ao informar o CNPJ, o sistema consulta a empresa e sugere o nome da propriedade: o nome fantasia ou, sem ele, a razão social. A sugestão só preenche o nome quando o campo está vazio e nunca substitui o que o colaborador digitou; o nome continua editável. O endereço vem do CEP, e não do CNPJ. A consulta é um auxílio e não impede o cadastro: sem resposta, o colaborador preenche o nome manualmente. Decisões de Eduardo Kipper de 2026-11-06 (decisão DOC-061 do Suricato) e de 2026-11-11 (revisão do docs-sura#244), na [TASK-DOC-061](../../../09-tasks/documentacao/task-doc-061-nome-sugerido-pelo-cnpj.md), conforme o [ADR-033 — Consulta de empresa por CNPJ com a BrasilAPI](../../../02-arquitetura/adrs/ADR-033-consulta-de-empresa-por-cnpj-com-brasilapi.md).
2. A propriedade é cadastrada Ativa; o colaborador não escolhe a situação.
3. O sistema valida os dados e a unicidade do CNPJ.
4. A propriedade é criada com o código interno gerado pelo sistema, e o cadastro fica registrado no histórico. O código não aparece nas telas.

Listar e consultar:

1. O colaborador abre a lista de propriedades, que mostra primeiro as de situação operacional.
2. O colaborador abre o detalhe, que mostra dados, situação, responsáveis, setores vinculados e quantidade de colaboradores.

Editar:

1. O colaborador altera os dados da propriedade. A situação não muda pela edição: a inativação e a reativação têm ações próprias.
2. O sistema confere se outra pessoa alterou a propriedade no meio tempo, conforme o [ADR-017](../../../02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md).
3. A alteração é salva e registrada no histórico.

Inativar:

1. O colaborador escolhe inativar a propriedade.
2. A confirmação informa quantos convites pendentes da propriedade serão cancelados, e o colaborador confirma.
3. O sistema verifica se não há usuários com vínculo ativo. Os convites pendentes não impedem a inativação: são cancelados automaticamente, e quem enviou cada convite é notificado no aplicativo, com o motivo. Transferências pendentes não impedem a inativação (`RN-ORG-137`).
4. A propriedade fica inativa, deixa de aparecer para seleção em novos vínculos e continua consultável.

## Fluxos alternativos e exceções

| Situação | Resultado esperado |
| --- | --- |
| CNPJ já cadastrado | O cadastro é recusado, e o colaborador é informado da duplicidade |
| CNPJ não encontrado na consulta, ou consulta sem resposta | Nada é sugerido; o colaborador preenche o nome manualmente, e o cadastro continua |
| Nome já digitado quando a consulta responde | O nome digitado é mantido, e a sugestão não o substitui |
| Campo obrigatório ausente ou inválido | O cadastro é recusado, e o colaborador é informado do campo |
| Cadastro que informa a situação | O cadastro é recusado: a propriedade é criada sempre Ativa |
| Edição que leva a propriedade para Inativa ou a tira de Inativa | A edição é recusada: a inativação e a reativação têm ações próprias |
| Propriedade alterada por outra pessoa durante a edição | A edição não é salva; o colaborador recarrega a propriedade e vê o que mudou |
| Inativação com usuários de vínculo ativo | A inativação é bloqueada, e o colaborador é informado da quantidade de usuários a transferir ou inativar antes e, separada, da quantidade de convites pendentes que seriam cancelados. **Ver colaboradores** abre a lista dos colaboradores vinculados à propriedade, de onde eles são transferidos |
| Inativação com convites pendentes | A inativação não é bloqueada: os convites são cancelados, quem enviou cada convite é notificado no aplicativo, com o motivo, e o convidado pode receber novo convite para outra propriedade |
| Propriedade já inativa | A inativação é recusada |
| Serviço de Arquivos indisponível | A propriedade é exibida sem a foto, e o restante dos dados aparece normalmente |
| Serviço de Usuários indisponível | A quantidade de colaboradores não é exibida, e a tela não deixa de funcionar |

## Regras relacionadas

As regras abaixo estão nas [Regras de negócio de Estrutura Organizacional](../regras-de-negocio.md) (status: em revisão).

| Regra | Aplicação nesta feature |
| --- | --- |
| `RN-ORG-02` | Código interno único da propriedade, no formato `PRO-0001`, gerado pelo sistema e não exibido nas telas |
| `RN-ORG-03`, `RN-ORG-04`, `RN-ORG-05`, `RN-ORG-08` e `RN-ORG-10` | Situações da propriedade e transições permitidas |
| `RN-ORG-198` e `RN-ORG-199` | Campos obrigatórios do cadastro e situação na criação |
| `RN-ORG-11` e `RN-ORG-12` | Sem exclusão em produção |
| `RN-ORG-13` a `RN-ORG-30` (a `RN-ORG-14` está descontinuada) | Bloqueios e efeitos da inativação e da reativação |
| `RN-ORG-31` a `RN-ORG-40` | Responsável obrigatório desde o cadastro, com um principal |
| `RN-ORG-134` a `RN-ORG-141` | Validação de impactos antes de alteração estrutural |
| `RN-ORG-163` e `RN-ORG-169` | Conteúdo do detalhe e ordem da listagem |
| `RN-ORG-137` | Transferências pendentes não impedem a inativação |

## Estados e validações

| Elemento | Comportamento |
| --- | --- |
| Obrigatórios | Tipo, nome, CNPJ, CEP, UF, cidade, logradouro e responsáveis (de 1 a 5, com um principal); telefone, e-mail, observações e foto são opcionais |
| Situação na criação | Sempre Ativa |
| Situação na edição | Não editável. Muda só pelas ações de inativar e reativar |
| Código interno | Gerado pelo sistema no formato `PRO-0001`, único, permanente e nunca reutilizado; não é informado no cadastro nem exibido nas telas |
| Foto | JPEG, PNG, WebP ou HEIC, até 10 MB, conforme o ADR-015 |
| CNPJ | Único entre as propriedades |
| Inativa | Continua consultável e não aceita novos vínculos |
| Edição concorrente | Recusada quando a propriedade mudou depois de carregada |

## Critérios de aceite

- [ ] Uma propriedade com dados válidos e CNPJ inédito é cadastrada e aparece na lista.
- [ ] Um cadastro com CNPJ já existente é recusado com mensagem de duplicidade.
- [ ] Um cadastro sem algum dos campos obrigatórios é recusado.
- [ ] A propriedade cadastrada fica Ativa, e o cadastro que informa a situação é recusado.
- [ ] A propriedade cadastrada recebe um código interno no formato `PRO-0001`, que não aparece nas telas.
- [ ] O detalhe mostra dados, situação, responsáveis, setores vinculados e quantidade de colaboradores.
- [ ] Uma edição feita sobre uma versão desatualizada da propriedade é recusada.
- [ ] Uma edição que informa a situação é recusada.
- [ ] A inativação de propriedade com usuários de vínculo ativo é bloqueada, com a quantidade de usuários informada e, separada, a de convites pendentes que seriam cancelados.
- [ ] No bloqueio da inativação, **Ver colaboradores** abre a lista dos colaboradores vinculados à propriedade.
- [ ] A inativação de propriedade com convites pendentes é concluída, e esses convites passam à situação cancelado.
- [ ] A confirmação da inativação informa, separada da de usuários, a quantidade de convites pendentes que serão cancelados.
- [ ] Uma transferência pendente não impede a inativação da propriedade.
- [ ] Uma propriedade inativa continua consultável e não aparece para seleção em novos vínculos.
- [ ] Com o Serviço de Arquivos indisponível, a propriedade é exibida sem a foto.
- [ ] Cadastro, edição e inativação ficam registrados no histórico.
- [ ] No cadastro, com o campo Nome vazio, um CNPJ encontrado na consulta preenche o nome sugerido, que o colaborador pode editar antes de salvar.
- [ ] Com o nome já digitado, a resposta da consulta por CNPJ não o substitui.
- [ ] A consulta por CNPJ não preenche nenhum campo do endereço.
- [ ] Com o CNPJ não encontrado ou a consulta sem resposta, o colaborador preenche o nome manualmente e conclui o cadastro.

## Referências

- [Contrato OpenAPI de Estrutura Organizacional](../../../04-contratos/openapi/estrutura-organizacional.openapi.yaml), operações `listProperties`, `getProperty`, `createProperty`, `updateProperty`, `inactivateProperty` e `lookupCompanyByDocument`
- [ADR-033 — Consulta de empresa por CNPJ com a BrasilAPI](../../../02-arquitetura/adrs/ADR-033-consulta-de-empresa-por-cnpj-com-brasilapi.md)
- [Casos de uso de Estrutura Organizacional](../casos-de-uso.md), seção 4 (status: em revisão)
- [ADR-015 — Fotos pelo Serviço de Arquivos](../../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md)
- [ADR-016 — Mutações de colaboradores no Serviço de Usuários](../../../02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md)
- [ADR-017 — Presença multivalorada e vínculo atômico de setores](../../../02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md)
- [TASK-ORG-001 — Vincular a foto da propriedade por `photoFileId`](../../../09-tasks/backend/task-org-001-foto-da-propriedade-por-filed.md), [TASK-ORG-002 — Controle otimista e vínculo atômico de setores](../../../09-tasks/backend/task-org-002-controle-otimista-e-vinculo-de-setores.md) e [TASK-ORG-005 — Consultar vínculos e contagens no Serviço de Usuários](../../../09-tasks/backend/task-org-005-consulta-de-vinculos-e-contagens.md)

## Pendências

Os campos obrigatórios, a situação na criação, o código interno, a retirada da suspensão temporária e o bloqueio por convites pendentes foram decididos por Eduardo Kipper em 2026-10-09 e 2026-10-13 e estão registrados na [TASK-DOC-042](../../../09-tasks/documentacao/task-doc-042-conciliar-estrutura-organizacional-com-as-decisoes-do-mvp.md).

> **Decisão:** pela decisão DOC-059 do Tech Lead, de 2026-10-29 (q1 a q3), confirmada em reunião em 2026-11-13, e DEC-013, de 2026-11-16, a propriedade só tem as situações Ativa e Inativa, é cadastrada sempre Ativa e só muda de situação por inativar e reativar ([ADR-037 — Propriedade só Ativa e Inativa](../../../02-arquitetura/adrs/ADR-037-propriedade-so-ativa-e-inativa.md)). A decisão substitui a escolha entre Ativa e Em implantação no cadastro e a passagem de Em implantação para Ativa pela edição, registradas em 2026-11-12 pela [TASK-DOC-059](../../../09-tasks/documentacao/task-doc-059-situacao-inicial-e-transicoes-da-propriedade.md) (`RN-ORG-08` e `RN-ORG-199`).

Os convites pendentes não impedem a inativação: são cancelados automaticamente, e quem enviou cada convite é notificado no aplicativo, com o motivo; o convidado pode receber novo convite para outra propriedade. A confirmação informa a quantidade de convites que serão cancelados, separada da de usuários. Fonte: decisões de Eduardo Kipper de 2026-10-31, registradas na [TASK-DOC-066](../../../09-tasks/documentacao/task-doc-066-bloqueios-de-inativacao-e-de-retirada-de-vinculo.md). Opções não escolhidas: os convites pendentes impedirem a inativação, como na `RN-ORG-16` (em revisão); a soma de usuários e convites em um único número, decidida por Guilherme Fischer em 2026-10-31. O bloqueio mostra os usuários e, separados, os convites pendentes que seriam cancelados, por decisão de Guilherme Fischer de 2026-11-07, registrada na TASK-DOC-066. Opção não escolhida: o bloqueio mostrar só os usuários.

**Ver colaboradores**, no bloqueio, abre a lista dos colaboradores vinculados à propriedade, para transferi-los, pela [DEC-075](https://suricatotask.lovable.app/decisoes) q6, aplicada na [SPEC-018 — Transferência de colaboradores](../../../../specs/018-transferencia-de-colaboradores/spec.md). Ela substitui, só para a propriedade, a decisão de Eduardo Kipper e Bianca Volpato de 2026-11-03, que abria a tela de usuários filtrada, registrada na [TASK-DOC-066](../../../09-tasks/documentacao/task-doc-066-bloqueios-de-inativacao-e-de-retirada-de-vinculo.md). Opções não escolhidas em 2026-11-03: a tela de colaboradores vinculados da TASK-ORG-034, com o rótulo "Ver colaboradores" ou "Ver vínculos", e o bloqueio sem ação.

A notificação do cancelamento dos convites vai, no aplicativo, para quem enviou cada convite, por decisão de Eduardo Kipper de 2026-11-05, registrada na [TASK-DOC-066](../../../09-tasks/documentacao/task-doc-066-bloqueios-de-inativacao-e-de-retirada-de-vinculo.md). Opções não escolhidas: por e-mail, ou por e-mail e no aplicativo.

> **PENDENTE:** o mecanismo de notificações no aplicativo, o texto da notificação e o serviço que a envia ainda não estão documentados.

> **PENDENTE:** validar com UX a confirmação que informa os convites a cancelar, como pedido por Eduardo Kipper em 2026-10-31, na TASK-UX-022. A operação de consulta prévia que dá essa contagem antes da confirmação fica PENDENTE no contrato até a TASK-UX-022, por decisão de Guilherme Fischer de 2026-11-07. Opções não escolhidas: propor já a operação, como desenho provisório; informar os convites só depois de concluída a ação.

> **PENDENTE (conflito):** a `RN-ORG-16` (em revisão) ainda trata os convites pendentes como impedimento. A conciliação fica para a TASK-DOC-052.

> **PENDENTE:** conciliar as regras com o contrato quanto ao motivo na inativação e na reativação, que o contrato não tem.

Os vários responsáveis da propriedade, com um principal, no cadastro, na edição, na reativação e na leitura, estão na [SPEC-013 — Responsáveis de propriedade e de setor](../../../../specs/013-responsaveis-de-propriedade-e-setor/spec.md), que passa a ser a referência dos responsáveis, e no [ADR-040 — Responsáveis da propriedade: lista, migração e efeitos da transferência](../../../02-arquitetura/adrs/ADR-040-responsaveis-da-propriedade-lista-e-transferencia.md).

Inativa e reativa a propriedade quem tem `structures.properties.update`, a mesma permissão da edição, por decisão de Eduardo Kipper de 2026-10-28, registrada na TASK-DOC-051 e na [Matriz de Permissões — Estrutura Organizacional](../matriz-de-permissoes.md).
