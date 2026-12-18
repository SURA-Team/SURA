---
tipo: adr
status: aprovado
identificador: ADR-061
decisao: aceito
modulo: gerenciamento-de-tarefas
area: arquitetura
atualizado_em: 2026-12-18
tags:
  - tipo/adr
  - status/aprovado
  - decisao/aceito
  - modulo/gerenciamento-de-tarefas
  - area/arquitetura
---

# ADR-061 — Avisos de tarefa e painel da equipe: leitura pelo gestor, recusa do painel e guarda dos avisos

| Campo | Valor |
| --- | --- |
| Status | Aceito |
| Data | 2026-12-10 |
| Decisores | Tech Lead (Eduardo Kipper) |
| Decisão no Suricato | `DEC-023` q2 (quem vê) e `DEC-024` q1 (guarda), na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes). A forma de conferir o gestor, a recusa do painel, as permissões e a guarda dos avisos são resposta do Tech Lead de 2026-12-10 às brechas T6, T7, T9 e T10 do planejamento de Tarefas (SPEC-037 e SPEC-038). Quem é o gestor do responsável principal do setor está na `DEC-093`, de Eduardo Kipper, de 2026-12-10 |
| Revisão | Em 2026-12-18, pela [SPEC-038 — Painel da equipe](../../../specs/038-painel-da-equipe/spec.md), registra a resposta da `DEC-093` (item 2 e consequências): o gestor do responsável principal do setor é o responsável principal da propriedade, e não ele mesmo |

## Contexto

O [ADR-047 — Quem atribui e quem vê tarefas](ADR-047-quem-atribui-e-quem-ve-tarefas.md) decidiu que o gestor organizacional do responsável vê a tarefa atribuída, pelo Painel da equipe, e deixou o mecanismo para a SPEC-038 — Painel da equipe (PR #180). As operações da SPEC-035 e da SPEC-036 abrem a tarefa só a quem criou e ao responsável. O [ADR-046 — Guarda e troca automática de responsável das tarefas](ADR-046-guarda-e-troca-automatica-de-responsavel-das-tarefas.md) fixou a guarda de 5 anos das tarefas e do histórico delas.

A SPEC-037 — Prazos e avisos (PR #179) cria o aviso de tarefa: um registro por destinatário, com o tipo, a tarefa, quem fez a ação, a hora e se a pessoa já o viu. Ele alimenta o push e o contador de novidades. A SPEC-038 mostra os indicadores e as tarefas da equipe a quem é gestor e recusa os demais (TAR 38.06). O [ADR-019 — Respostas de autorização](ADR-019-respostas-autorizacao.md) reserva o 403 com `details.requiredPermission` para a permissão ausente, e quem pede o painel já tem a permissão de leitura de tarefas.

O gestor organizacional vem das `RN-ORG-113` a `RN-ORG-116`, resolvidas pelo Serviço de Estrutura Organizacional, e depende dos responsáveis da SPEC-013 e da SPEC-009.

Os ADR-046 e ADR-047 entram na `dev` com a SPEC-035 (PR #177). Por isso, este ADR só recebe merge depois dela.

A decisão é de mão única pelo [ADR-032 — Quem decide e como se aprova](ADR-032-quem-decide-e-como-se-aprova.md): muda quem vê as tarefas de quem, cria uma resposta de autorização e guarda dado pessoal novo.

## Decisão

1. **Sem permissão nova.** O painel da equipe, a busca na equipe (SPEC-039) e o contador e a marca de novidades (SPEC-037) usam `tasks.tasks.read`. Ser gestor não é permissão de perfil: é derivado da estrutura e conferido no servidor a cada pedido.
2. **Como o servidor sabe que a pessoa é gestor.** A cada pedido do painel, da busca na equipe ou de uma tarefa da equipe, o Serviço de Gerenciamento de Tarefas pergunta ao Serviço de Estrutura Organizacional, por rota interna com o token de serviço do [ADR-031](ADR-031-autenticacao-entre-servicos-e-rotas-internas.md), de quais pares de propriedade e setor a pessoa é o gestor organizacional (`RN-ORG-113` a `RN-ORG-116`). O responsável principal do setor responde ao responsável principal da propriedade (`DEC-093`): Estrutura Organizacional devolve esses principais à parte dos pares, porque o principal da propriedade vê as tarefas deles, e não as dos demais colaboradores do setor. Depois, pergunta ao Serviço de Usuários quem está ativo naqueles pares, pelo vínculo atual, e não pela propriedade e pelo setor guardados na tarefa, que podem estar defasados em até 15 minutos ([ADR-046](ADR-046-guarda-e-troca-automatica-de-responsavel-das-tarefas.md), item 5). Não há cache nem réplica. Se Estrutura ou Usuários não responderem, a resposta é HTTP 503 `SERVICE_UNAVAILABLE` (*fail closed*).
3. **O que o gestor faz com a tarefa da equipe.** O gestor lê a tarefa atribuída a alguém da equipe, nunca o lembrete. Qualquer alteração numa tarefa que ele não criou e da qual não é o responsável é recusada com HTTP 409 `TASK_ACTION_NOT_ALLOWED`, como na SPEC-036. A tarefa de quem não é da equipe continua com HTTP 404 `TASK_NOT_FOUND` ([ADR-047](ADR-047-quem-atribui-e-quem-ve-tarefas.md), item 5).
4. **Recusa do painel.** Quem não é gestor de ninguém e pede o painel ou a busca na equipe recebe HTTP 403 com o código novo `TASK_TEAM_NOT_MANAGER`, com `details` vazio. É uma segunda exceção ao "Detalhe do 403" do ADR-019, ao lado da recusa do serviço chamador: a pessoa tem `tasks.tasks.read` e não há permissão a informar. O aplicativo já esconde a entrada do painel, e o código cobre o acesso direto.
5. **O aviso de tarefa guarda o mínimo.** O aviso guarda o tipo, a tarefa, o destinatário, quem fez a ação, a data e a hora e quando foi visto, sem título nem descrição da tarefa. O push que sai dele segue o [ADR-060 — Push do aplicativo por FCM e APNs, com o registro do aparelho no Serviço de Chat](ADR-060-push-do-aplicativo-por-fcm-e-apns.md) e também não leva título nem descrição.
6. **Guarda dos avisos.** O aviso visto é apagado 30 dias depois de visto. O aviso ainda não visto segue a tarefa e é apagado junto com ela, pela rotina de guarda do ADR-046. Os dois apagamentos são feitos pela mesma rotina diária, com o usuário de banco que já tem a permissão de exclusão.

## Consequências

- Quando a SPEC-035 entrar na `dev`, a classe Gerenciamento de Tarefas do ADR-019 ganha `TASK_TEAM_NOT_MANAGER` (403) e a segunda exceção do "Detalhe do 403". O ADR-046 e o ADR-047 ganham a linha "Revisão" apontando para este ADR. As três alterações entram no PR do plano da SPEC-038, junto com o contrato de Gerenciamento de Tarefas.
- A rota interna do item 2 é uma só com a `getUserManagedUnits` que a SPEC-002 planejou em Estrutura Organizacional. A SPEC-038 acrescenta a ela, como campo opcional, os pares em que a pessoa é o gestor, e acrescenta `gerenciamento-de-tarefas` ao `x-sura-consumidor`. A implementação espera o merge da SPEC-013 e da SPEC-009.
- Cada abertura do painel faz duas consultas síncronas a outros serviços. O plano da SPEC-038 mede a latência contra o SC-001 dela (3 segundos).
- Pela `DEC-093`, o principal da propriedade vê no painel as tarefas do responsável principal de cada setor. Na inativação ([ADR-046](ADR-046-guarda-e-troca-automatica-de-responsavel-das-tarefas.md)), a tarefa do principal do setor que ainda consta na lista do setor passa ao principal da propriedade; se a saída dele da lista já foi aplicada, vale o gestor vigente do par. A regra está nas `RN-ORG-114` e `RN-ORG-115`. Para desfazer, basta tirar `sectorManagers` de `getUserManagedUnits` e o `userId` de `resolveOrganizationalManager`.
- Os avisos vistos não servem de histórico: 30 dias depois, a pessoa não sabe mais quando viu um aviso. O histórico funcional da tarefa ([ADR-029](ADR-029-historico-funcional-separado-da-auditoria.md)) continua com o que aconteceu com ela.
- Para desfazer a leitura pelo gestor, basta tirar o papel de leitura no servidor. Para trocar a recusa do painel por 403 `FORBIDDEN` com permissão própria, é preciso criar a permissão, concedê-la aos perfis e mudar o contrato. Os avisos já apagados não voltam.

## Alternativas consideradas

| Alternativa | Por que não |
| --- | --- |
| Permissão própria do painel, como `tasks.team.read` | Obrigaria a conceder a permissão em todos os perfis e ainda assim conferir quem é gestor. O ADR-047 e a `DEC-023` q2 já dizem quem vê |
| Conferir o gestor pela propriedade e pelo setor guardados na tarefa | O painel e o detalhe poderiam discordar por até 15 minutos depois de uma transferência, e a pessoa transferida continuaria visível ao gestor antigo |
| 404 para quem não é gestor e pede o painel | O painel não é um recurso de outra pessoa a esconder, e o aplicativo precisa distinguir "sem equipe" de "não encontrado" para mostrar o TAR 38.06 |
| 403 `FORBIDDEN` sem `requiredPermission` | Contraria o "Detalhe do 403" do ADR-019 sem registrar a exceção |
| Guardar os avisos pelos 5 anos da tarefa | O aviso não tem uso depois de visto, e guardar por 5 anos quem viu o quê e quando não tem finalidade (minimização da LGPD) |

## Referências

- [ADR-046 — Guarda e troca automática de responsável das tarefas](ADR-046-guarda-e-troca-automatica-de-responsavel-das-tarefas.md);
- [ADR-047 — Quem atribui e quem vê tarefas](ADR-047-quem-atribui-e-quem-ve-tarefas.md);
- [ADR-019 — Respostas de autorização](ADR-019-respostas-autorizacao.md);
- [ADR-031 — Autenticação entre serviços e rotas internas](ADR-031-autenticacao-entre-servicos-e-rotas-internas.md);
- [ADR-060 — Push do aplicativo por FCM e APNs, com o registro do aparelho no Serviço de Chat](ADR-060-push-do-aplicativo-por-fcm-e-apns.md) (PR #206);
- [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md), `RN-ORG-113` a `RN-ORG-116`;
- SPEC-037 — Prazos e avisos (PR #179), SPEC-038 — Painel da equipe (PR #180) e SPEC-039 — Busca e filtros de tarefas (PR #181).
