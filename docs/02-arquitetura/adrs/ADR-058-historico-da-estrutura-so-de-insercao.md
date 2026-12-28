---
tipo: adr
status: aprovado
identificador: ADR-058
decisao: aceito
modulo: estrutura-organizacional
area: arquitetura
atualizado_em: 2026-12-09
tags:
  - tipo/adr
  - status/aprovado
  - decisao/aceito
  - modulo/estrutura-organizacional
  - area/arquitetura
---

# ADR-058 — Histórico da Estrutura Organizacional só de inserção, com os nomes gravados no item

| Campo | Valor |
| --- | --- |
| Status | Aceito |
| Data | 2026-12-09 |
| Decisores | Tech Lead (Eduardo Kipper) |
| Decisão no Suricato | Sem id próprio. Resposta do Tech Lead de 2026-12-09 à brecha T7 do planejamento da SPEC-012 — Histórico de propriedades, setores e cargos (PR #193), junto com as brechas T8, T9 e T11. Os nomes gravados no item vêm do esclarecimento de Eduardo Kipper de 2026-12-02, na mesma spec |

## Contexto

O [ADR-029 — Histórico funcional separado da trilha de auditoria](ADR-029-historico-funcional-separado-da-auditoria.md) põe o histórico funcional no banco do serviço dono do registro, gravado na mesma transação da alteração, e dá ao usuário de banco da aplicação só inclusão e leitura. O [ADR-035 — Histórico da estrutura no detalhe e permissão própria de consulta](ADR-035-historico-da-estrutura-no-detalhe-e-permissao-propria.md) define as ações, o formato `HistoryEntry` e a permissão `structures.history.read`. Nenhum dos dois diz como a imutabilidade é garantida no banco do Serviço de Estrutura Organizacional (`org-api`) nem o que o item guarda das pessoas e das referências.

A SPEC-012 pede que o item não possa ser alterado nem excluído, "inclusive pela conta com que a aplicação acessa o histórico" (FR-003 e cenário 7 da história 1), e que o item guarde o nome de quem alterou e o de cada referência como eram no momento da alteração, sem consultar o Serviço de Usuários na leitura (FR-014). O [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml) deixa isso `PENDENTE` em `HistoryActor.name` e em `HistoryChange`.

No ambiente local, o usuário de banco do `org-api` é dono do banco e das tabelas e roda as migrações na partida ([ADR-022 — Ambiente de desenvolvimento local](ADR-022-ambiente-de-desenvolvimento-local.md)). O dono de uma tabela pode devolver a si mesmo um privilégio revogado, e por isso a revogação sozinha não impede a alteração.

A decisão é de mão única pelo [ADR-032 — Quem decide e como se aprova](ADR-032-quem-decide-e-como-se-aprova.md), porque fixa um formato persistido.

## Decisão

1. **Tabela própria no `org-api`.** O histórico de propriedade, setor, setor na propriedade e cargo fica em tabela própria do banco do `org-api`, separada das tabelas dos registros, conforme o [ADR-001 — Persistência por microsserviço](ADR-001-persistencia-por-microsservico.md). As colunas e o número de tabelas ficam no `plan.md` da SPEC-012; as regras abaixo valem para toda tabela de histórico.
2. **Só inserção e leitura para a aplicação.** O papel com que a aplicação acessa o banco recebe `INSERT` e `SELECT` na tabela do histórico, e a migração que a cria revoga dele `UPDATE`, `DELETE` e `TRUNCATE`.
3. **Gatilho de recusa.** A tabela tem um gatilho que recusa, com erro, todo `UPDATE`, `DELETE` e `TRUNCATE`, qualquer que seja o papel. É ele que protege o histórico quando o papel da aplicação é também o dono da tabela.
4. **Nomes gravados no item.** O item guarda o identificador e o nome de quem fez a alteração e, em cada campo que é referência (responsável, setores, cargos), o identificador e o nome no momento da alteração, além da data e hora. A leitura não consulta o Serviço de Usuários, e o item continua com o nome antigo se a pessoa mudar de nome ou for inativada. O nome de quem alterou vem do token ou, sem ele, de `lookupUsersByIds`; se o Serviço de Usuários não responder, o item é gravado com o nome nulo, sem bloquear a alteração (T11).
5. **Gravação na transação da alteração.** O item é gravado na mesma transação do repositório que grava a alteração, por um registrador único que os serviços chamam, em vez de cada serviço montar o item (T8).
6. **Todos os caminhos de uso normal gravam item.** Inclusive a troca e o encerramento automático de responsáveis, a inativação da propriedade, a mudança dos setores do tipo de propriedade e os efeitos automáticos sobre cargos. O histórico começa na entrega da SPEC-012: a migração de dados da SPEC-005 não grava item, e nada é preenchido a partir da auditoria (T9).

## Consequências

- `HistoryActor.name` e `HistoryChange` deixam de ter `PENDENTE` no contrato, que é ajustado no PR do plano da SPEC-012.
- **Migrações.** Uma migração pode acrescentar coluna ou índice à tabela do histórico, mas não pode alterar nem apagar itens: o gatilho recusa. Corrigir ou excluir um item é a exclusão técnica excepcional de `RN-ORG-159`, feita por quem tem acesso administrativo ao banco, fora do fluxo normal. Voltar a migração que cria a tabela apaga o histórico.
- **Retenção.** O histórico é guardado por tempo indeterminado (`RN-ORG-157`) e não tem rotina de descarte. A auditoria segue à parte, com 5 anos em armazenamento imutável, conforme o [ADR-008 — Retenção e integridade da auditoria](ADR-008-retencao-e-integridade-da-auditoria.md), e cada alteração continua emitindo o evento de "Alterações de cadastro" (FR-012 da SPEC-012). O gatilho não torna o histórico prova: quem administra o banco ainda pode desligá-lo, e em disputa vale a auditoria (ADR-029).
- **LGPD.** Com o nome gravado no item, o histórico guarda dado pessoal por tempo indeterminado. Isso agrava a pendência de validação jurídica do ADR-029. Se o jurídico limitar a retenção, apagar ou anonimizar nomes antigos exige a intervenção técnica de `RN-ORG-159` e uma revisão deste ADR.
- Uma falha do Serviço de Usuários não impede alterar a estrutura, mas deixa itens sem o nome de quem alterou, para sempre.
- Para desfazer, os itens já gravados continuam com os nomes antigos: passar a consultar o nome na leitura exige mudar o contrato e conviver com dois formatos. Tirar o gatilho é só uma migração.

## Alternativas consideradas

| Alternativa | Por que não |
| --- | --- |
| Só revogar `UPDATE` e `DELETE` do papel da aplicação | Enquanto o papel da aplicação for dono da tabela, ele pode devolver a si o privilégio. Não atende ao cenário 7 da história 1 da SPEC-012 |
| Só o gatilho, sem revogar | Contraria o ADR-029, que dá ao usuário da aplicação só inclusão e leitura, e deixa uma barreira só |
| Consultar o nome no Serviço de Usuários na leitura | A tela de histórico passaria a depender do Serviço de Usuários e mostraria o nome atual, não o de quando a alteração foi feita (FR-014 da SPEC-012) |
| Preencher o histórico com a auditoria anterior à entrega | Esclarecimento de 2026-12-02 da SPEC-012: o histórico começa na entrega, e a auditoria fica separada (ADR-029) |

## Referências

- [ADR-029 — Histórico funcional separado da trilha de auditoria](ADR-029-historico-funcional-separado-da-auditoria.md);
- [ADR-035 — Histórico da estrutura no detalhe e permissão própria de consulta](ADR-035-historico-da-estrutura-no-detalhe-e-permissao-propria.md);
- [ADR-008 — Retenção e integridade da auditoria](ADR-008-retencao-e-integridade-da-auditoria.md);
- [ADR-001 — Persistência por microsserviço](ADR-001-persistencia-por-microsservico.md);
- [FEAT-ORG-006 — Histórico de propriedades, setores e cargos](../../03-modulos/estrutura-organizacional/features/feat-org-006-historico-da-estrutura-organizacional.md);
- [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md), `RN-ORG-147` a `RN-ORG-160`;
- [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml), `HistoryEntry`, `HistoryActor` e `HistoryChange`;
- SPEC-012 — Histórico de propriedades, setores e cargos (PR #193), FR-003, FR-012, FR-014 e cenários 6 e 7 da história 1.
