---
tipo: adr
status: aprovado
identificador: ADR-040
decisao: aceito
modulo: estrutura-organizacional
area: arquitetura
atualizado_em: 2026-12-03
tags:
  - tipo/adr
  - status/aprovado
  - decisao/aceito
  - modulo/estrutura-organizacional
  - area/arquitetura
---

# ADR-040 — Responsáveis da propriedade: lista, migração e efeitos da transferência

| Campo | Valor |
| --- | --- |
| Status | Aceito |
| Data | 2026-11-27 |
| Decisores | Eduardo Kipper, no esclarecimento (2026-11-25) e no planejamento (2026-11-27) da SPEC-013 |
| Spec | [SPEC-013 — Responsáveis de propriedade e de setor](../../../specs/013-responsaveis-de-propriedade-e-setor/spec.md) |

## Contexto

As regras `RN-ORG-31` a `RN-ORG-40` já previam vários responsáveis por propriedade, com um principal, conforme a decisão do Tech Lead de 2026-10-28 registrada na [TASK-DOC-083](../../09-tasks/documentacao/task-doc-083-definir-os-responsaveis-de-propriedade-e-de-setor.md). O contrato, o `org-api` e o aplicativo, porém, guardavam um único responsável (`managerId`).

Levar a lista ao sistema exige decisões que passam no teste de mão única do [ADR-032 — Quem decide e como se aprova](ADR-032-quem-decide-e-como-se-aprova.md):

- a migração altera dado já salvo (a coluna `properties.manager_id`);
- a responsabilidade passa a acompanhar a transferência do usuário. No hotel, quem responde pelas pastas em Arquivos é o responsável da propriedade (decisão de 2026-10-28), então isso muda quem acessa o quê;
- quem inativa ou transfere passa a escolher o novo principal da propriedade, o que toca em permissões.

## Decisão

1. **Até 5 responsáveis por propriedade ativa, com exatamente um principal.** É o mesmo limite do setor (`RN-ORG-42`). O servidor nunca promove um adicional sozinho (`RN-ORG-38`).
2. **A lista fica numa tabela própria do `org-api`, e a coluna `manager_id` sai.** A migração copia o responsável atual de cada propriedade não inativa como principal: a ativa e a em implantação, status que existe até a TASK-ORG-052, para que esta não perca o responsável. A tabela guarda só os responsáveis em vigor, e o encerramento fica no histórico da propriedade e na auditoria (ADR-029 e ADR-008).
3. **Na transferência para outra propriedade, a responsabilidade pela propriedade de origem acompanha o usuário.** Ela é encerrada na origem, e o usuário entra como adicional no destino. Isso vale só para a propriedade de origem: as outras propriedades pelas quais ele responde, como as do gerente regional, não mudam (`RN-ORG-50` e `RN-ORG-51`). Se o destino já tem 5 responsáveis, a transferência segue sem criar a responsabilidade no destino, com um aviso a quem transferiu. A transferência na mesma propriedade não muda os responsáveis.
4. **A transferência e a inativação respeitam o último responsável e o principal.** As duas ficam bloqueadas quando o usuário é o único responsável de uma propriedade afetada (`RN-ORG-39` e `RN-USER-85`). Quando ele é o principal e há outros responsáveis, quem faz a operação escolhe o novo principal, no mesmo fluxo, entre os que ficam.
5. **Para escolher o novo principal, basta a permissão da própria operação** (`users.users.transfer` ou `users.users.inactivate`), com as travas e o alcance do [ADR-030](ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md). A escolha fica limitada aos responsáveis que já estão na propriedade.
6. **O Serviço de Usuários valida em Estrutura Organizacional antes de gravar e aplica o efeito antes do commit.** As duas operações internas seguem o [ADR-031](ADR-031-autenticacao-entre-servicos-e-rotas-internas.md), e a aplicação é idempotente pela chave da transferência ou da inativação. A falha na aplicação devolve 503 e não muda nada no Serviço de Usuários.

## Consequências

- **Contratos.** O [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml) ganha `managers` na leitura e na escrita da propriedade e as operações internas `checkUserPropertyManagerChange` e `applyUserPropertyManagerChange`. `managerId` e `managerName` continuam na leitura, com o principal, marcados como obsoletos. Retirá-los da leitura exige novo ADR. O [Contrato OpenAPI de Usuários](../../04-contratos/openapi/usuarios.openapi.yaml) ganha `primaryManagers` em `transferUser` e `inactivateUser`, o código `USER_IS_PRIMARY_PROPERTY_MANAGER` e o aviso `PROPERTY_MANAGERS_LIMIT_REACHED`.
- **Acesso a Arquivos.** Quem é transferido de um hotel perde, na mesma operação, o que vinha de ser responsável por ele, e ganha o que vem de ser responsável pelo destino. A TASK-DOC-082 lê os responsáveis atuais e não precisa tratar a transferência.
- **Risco residual.** Se o commit do Serviço de Usuários falhar depois de Estrutura Organizacional aplicar o efeito, a responsabilidade muda sem o vínculo mudar. O log do Serviço de Usuários e a auditoria de Estrutura Organizacional guardam a mesma chave da operação, para a correção manual.
- **Desfazer.** Voltar a um único responsável exige nova migração que mantenha só o principal, a retirada de `managers` dos contratos e um novo ADR.

## Alternativas consideradas

- **Sem limite de responsáveis.** Descartada para manter a regra igual à do setor e a lista da tela curta.
- **Manter a responsabilidade na transferência.** Combinava com a `RN-ORG-51`, mas deixaria o gerente operacional transferido respondendo pelo hotel de onde saiu.
- **Quem transfere decidir, a cada vez, o que acontece com cada responsabilidade.** Mais flexível, mas acrescentaria uma escolha a toda transferência.
- **Bloquear a operação até alguém escolher o novo principal na edição da propriedade.** Seguia o padrão da `RN-USER-85`, mas obrigava a duas operações separadas.
- **Exigir também `structures.properties.update` para escolher o novo principal.** Quem inativa precisaria pedir a outra pessoa que editasse a propriedade antes.
- **Outbox com processo de reenvio, ou aplicação depois do commit.** O primeiro acrescenta infraestrutura. O segundo pode deixar o responsável errado e o acesso às pastas indevido.

## Referências

- [SPEC-013 — Responsáveis de propriedade e de setor](../../../specs/013-responsaveis-de-propriedade-e-setor/spec.md), com a [pesquisa](../../../specs/013-responsaveis-de-propriedade-e-setor/research.md) (D1 a D9)
- [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md): `RN-ORG-21`, `RN-ORG-31` a `RN-ORG-42`, `RN-ORG-46`, `RN-ORG-50`, `RN-ORG-51` e `RN-ORG-111`
- [ADR-036 — Permissões dos responsáveis do setor na propriedade](ADR-036-permissoes-dos-responsaveis-do-setor-na-propriedade.md)
- [ADR-016](ADR-016-mutacoes-colaboradores-servico-usuarios.md), [ADR-029](ADR-029-historico-funcional-separado-da-auditoria.md), [ADR-030](ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md) e [ADR-031](ADR-031-autenticacao-entre-servicos-e-rotas-internas.md)
