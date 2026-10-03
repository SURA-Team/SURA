---
tipo: feature
status: aprovado
identificador: FEAT-ORG-001
modulo: estrutura-organizacional
area: produto
atualizado_em: 2026-10-02
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-03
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

1. O colaborador informa os dados da propriedade, o responsável e, se quiser, a foto.
2. O sistema valida os dados e a unicidade do CNPJ.
3. A propriedade é criada, e o cadastro fica registrado no histórico.

Listar e consultar:

1. O colaborador abre a lista de propriedades, que mostra primeiro as de situação operacional.
2. O colaborador abre o detalhe, que mostra dados, situação, responsáveis, setores vinculados e quantidade de colaboradores.

Editar:

1. O colaborador altera os dados da propriedade.
2. O sistema confere se outra pessoa alterou a propriedade no meio tempo, conforme o [ADR-017](../../../02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md).
3. A alteração é salva e registrada no histórico.

Inativar:

1. O colaborador escolhe inativar a propriedade e confirma.
2. O sistema verifica se não há usuários com vínculo ativo nem pré-cadastros em andamento.
3. A propriedade fica inativa, deixa de aparecer para seleção em novos vínculos e continua consultável.

## Fluxos alternativos e exceções

| Situação | Resultado esperado |
| --- | --- |
| CNPJ já cadastrado | O cadastro é recusado, e o colaborador é informado da duplicidade |
| Propriedade alterada por outra pessoa durante a edição | A edição não é salva; o colaborador recarrega a propriedade e vê o que mudou |
| Inativação com usuários de vínculo ativo | A inativação é bloqueada, e o colaborador é informado da quantidade de usuários a transferir ou inativar antes |
| Inativação com pré-cadastros em andamento | A inativação é bloqueada |
| Propriedade já inativa | A inativação é recusada |
| Serviço de Arquivos indisponível | A propriedade é exibida sem a foto, e o restante dos dados aparece normalmente |
| Serviço de Usuários indisponível | A quantidade de colaboradores não é exibida, e a tela não deixa de funcionar |

## Regras relacionadas

As regras abaixo estão nas [Regras de negócio de Estrutura Organizacional](../regras-de-negocio.md) (status: em revisão; numeração provisória).

| Regra | Aplicação nesta feature |
| --- | --- |
| `RB-GCA-071` | Código interno único da propriedade |
| `RB-GCA-072` a `RB-GCA-078` | Situações da propriedade e transições permitidas |
| `RB-GCA-079` e `RB-GCA-079-A` | Sem exclusão em produção |
| `RB-GCA-085` a `RB-GCA-085-Q` | Bloqueios e efeitos da inativação e da reativação |
| `RB-GCA-086` a `RB-GCA-086-I` | Responsável obrigatório desde o cadastro, com um principal |
| `RB-GCA-109` a `RB-GCA-109-G` | Validação de impactos antes de alteração estrutural |
| `RB-GCA-113-B` e `RB-GCA-113-H` | Conteúdo do detalhe e ordem da listagem |

## Estados e validações

| Elemento | Comportamento |
| --- | --- |
| Foto | JPEG, PNG, WebP ou HEIC, até 10 MB, conforme o ADR-015 |
| CNPJ | Único entre as propriedades |
| Inativa | Continua consultável e não aceita novos vínculos |
| Edição concorrente | Recusada quando a propriedade mudou depois de carregada |

## Critérios de aceite

- [ ] Uma propriedade com dados válidos e CNPJ inédito é cadastrada e aparece na lista.
- [ ] Um cadastro com CNPJ já existente é recusado com mensagem de duplicidade.
- [ ] O detalhe mostra dados, situação, responsáveis, setores vinculados e quantidade de colaboradores.
- [ ] Uma edição feita sobre uma versão desatualizada da propriedade é recusada.
- [ ] A inativação de propriedade com usuários de vínculo ativo é bloqueada, com a quantidade de usuários informada.
- [ ] Uma propriedade inativa continua consultável e não aparece para seleção em novos vínculos.
- [ ] Com o Serviço de Arquivos indisponível, a propriedade é exibida sem a foto.
- [ ] Cadastro, edição e inativação ficam registrados no histórico.

## Referências

- [Contrato OpenAPI de Estrutura Organizacional](../../../04-contratos/openapi/estrutura-organizacional.openapi.yaml), operações `listProperties`, `getProperty`, `createProperty`, `updateProperty` e `inactivateProperty`
- [Casos de uso de Estrutura Organizacional](../casos-de-uso.md), seção 4 (status: em revisão)
- [ADR-015 — Fotos pelo Serviço de Arquivos](../../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md)
- [ADR-016 — Mutações de colaboradores no Serviço de Usuários](../../../02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md)
- [ADR-017 — Presença multivalorada e vínculo atômico de setores](../../../02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md)
- [TASK-ORG-001 — Vincular a foto da propriedade por `photoFileId`](../../../09-tasks/backend/task-org-001-foto-da-propriedade-por-filed.md), [TASK-ORG-002 — Controle otimista e vínculo atômico de setores](../../../09-tasks/backend/task-org-002-controle-otimista-e-vinculo-de-setores.md) e [TASK-ORG-005 — Consultar vínculos e contagens no Serviço de Usuários](../../../09-tasks/backend/task-org-005-consulta-de-vinculos-e-contagens.md)

## Pendências

> **PENDENTE:** definir os campos obrigatórios do cadastro, a situação inicial de uma nova propriedade e a regra de geração do código interno, conforme a seção 23.2 das Regras de negócio de Estrutura Organizacional.

> **PENDENTE:** conciliar as regras com o contrato. As regras preveem a situação "Temporariamente suspensa" com motivo e prazo, código interno, vários responsáveis com um principal, motivo na inativação, reativação e bloqueio por pré-cadastros. O contrato não tem nenhum desses elementos.

> **PENDENTE:** conciliar quem pode inativar. Os Casos de uso atribuem a ação só ao Administrador; a Matriz de permissões a atribui também a Recursos Humanos.
