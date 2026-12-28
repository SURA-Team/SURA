---
tipo: adr
status: aprovado
identificador: ADR-061
decisao: aceito
modulo: gerenciamento-de-tarefas
area: arquitetura
atualizado_em: 2026-12-19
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
| Revisão | Em 2026-12-14, pela SPEC-040 — Notificações do SURA (PR #212), decisão do Tech Lead: o aviso de tarefa e a situação de visto ficam na central do Serviço de Notificações, e não no Serviço de Gerenciamento de Tarefas (itens 1, 5 e 6, consequências e alternativas). A guarda passa a 30 dias da data do aviso, visto ou não (`DEC-110` q3). Nada disso tinha código. Os itens 2, 3 e 4 permanecem. Em 2026-12-18, pela [SPEC-038 — Painel da equipe](../../../specs/038-painel-da-equipe/spec.md), registra a resposta da `DEC-093` (item 2 e consequências): o gestor do responsável principal do setor é o responsável principal da propriedade, e não ele mesmo. Em 2026-12-19, no merge da SPEC-002 na branch da SPEC-038, a rota do item 2 ganha nome próprio, separada da `getUserManagedUnits` da SPEC-002 (consequências), e a recusa do painel passa a ser a terceira exceção do 403 do ADR-019, depois de `FOLDER_ACCESS_DENIED` (item 4) |

## Contexto

O [ADR-047 — Quem atribui e quem vê tarefas](ADR-047-quem-atribui-e-quem-ve-tarefas.md) decidiu que o gestor organizacional do responsável vê a tarefa atribuída, pelo Painel da equipe, e deixou o mecanismo para a SPEC-038 — Painel da equipe (PR #180). As operações da SPEC-035 e da SPEC-036 abrem a tarefa só a quem criou e ao responsável. O [ADR-046 — Guarda e troca automática de responsável das tarefas](ADR-046-guarda-e-troca-automatica-de-responsavel-das-tarefas.md) fixou a guarda de 5 anos das tarefas e do histórico delas.

A SPEC-037 — Prazos e avisos (PR #179) define os avisos de tarefa: tipos, quem recebe, horários e textos. Eles alimentam o push, a central de notificações e o contador de novidades. Pelo FR-001 da SPEC-040, nenhum módulo guarda aviso por conta própria. A SPEC-038 mostra os indicadores e as tarefas da equipe a quem é gestor e recusa os demais (TAR 38.06). O [ADR-019 — Respostas de autorização](ADR-019-respostas-autorizacao.md) reserva o 403 com `details.requiredPermission` para a permissão ausente, e quem pede o painel já tem a permissão de leitura de tarefas.

O gestor organizacional vem das `RN-ORG-113` a `RN-ORG-116`, resolvidas pelo Serviço de Estrutura Organizacional, e depende dos responsáveis da SPEC-013 e da SPEC-009.

Os ADR-046 e ADR-047 entram na `dev` com a SPEC-035 (PR #177). Por isso, este ADR só recebe merge depois dela.

A decisão é de mão única pelo [ADR-032 — Quem decide e como se aprova](ADR-032-quem-decide-e-como-se-aprova.md): muda quem vê as tarefas de quem, cria uma resposta de autorização e guarda dado pessoal novo.

## Decisão

1. **Sem permissão nova.** O painel da equipe e a busca na equipe (SPEC-039) usam `tasks.tasks.read`. O contador e a marca de novidades (SPEC-037) vêm dos avisos da própria pessoa, na central, que só exige autenticação. Ser gestor não é permissão de perfil: é derivado da estrutura e conferido no servidor a cada pedido.
2. **Como o servidor sabe que a pessoa é gestor.** A cada pedido do painel, da busca na equipe ou de uma tarefa da equipe, o Serviço de Gerenciamento de Tarefas pergunta ao Serviço de Estrutura Organizacional, por rota interna com o token de serviço do [ADR-031](ADR-031-autenticacao-entre-servicos-e-rotas-internas.md), de quais pares de propriedade e setor a pessoa é o gestor organizacional (`RN-ORG-113` a `RN-ORG-116`). O responsável principal do setor responde ao responsável principal da propriedade (`DEC-093`): Estrutura Organizacional devolve esses principais à parte dos pares, porque o principal da propriedade vê as tarefas deles, e não as dos demais colaboradores do setor. Depois, pergunta ao Serviço de Usuários quem está ativo naqueles pares, pelo vínculo atual, e não pela propriedade e pelo setor guardados na tarefa, que podem estar defasados em até 15 minutos ([ADR-046](ADR-046-guarda-e-troca-automatica-de-responsavel-das-tarefas.md), item 5). Não há cache nem réplica. Se Estrutura ou Usuários não responderem, a resposta é HTTP 503 `SERVICE_UNAVAILABLE` (*fail closed*).
3. **O que o gestor faz com a tarefa da equipe.** O gestor lê a tarefa atribuída a alguém da equipe, nunca o lembrete. Qualquer alteração numa tarefa que ele não criou e da qual não é o responsável é recusada com HTTP 409 `TASK_ACTION_NOT_ALLOWED`, como na SPEC-036. A tarefa de quem não é da equipe continua com HTTP 404 `TASK_NOT_FOUND` ([ADR-047](ADR-047-quem-atribui-e-quem-ve-tarefas.md), item 5).
4. **Recusa do painel.** Quem não é gestor de ninguém e pede o painel ou a busca na equipe recebe HTTP 403 com o código novo `TASK_TEAM_NOT_MANAGER`, com `details` vazio. É a terceira exceção ao "Detalhe do 403" do ADR-019, ao lado da recusa do serviço chamador e de `FOLDER_ACCESS_DENIED`, de Arquivos: a pessoa tem `tasks.tasks.read` e não há permissão a informar. O aplicativo já esconde a entrada do painel, e o código cobre o acesso direto.
5. **O aviso de tarefa fica na central.** O Serviço de Gerenciamento de Tarefas não guarda o aviso nem quando ele foi visto: publica o aviso no Serviço de Notificações, pelo [ADR-060 — Push do aplicativo por FCM e APNs e central de avisos, no Serviço de Notificações](ADR-060-push-do-aplicativo-por-fcm-e-apns.md). O aviso leva só o tipo, a tarefa, o destinatário, quem fez a ação e a data e a hora, sem título nem descrição da tarefa, no push e na central. O contador de novidades e a marca de novo no item vêm dos avisos de tarefa não lidos da central.
6. **O que fica no Serviço de Tarefas.** Ficam duas coisas, que são trabalho pendente e não aviso: a agenda dos avisos de prazo, que diz quando cada um sai, e o pedido de envio ainda não aceito pelo Serviço de Notificações (item 8 do ADR-060). A linha da agenda é apagada quando o aviso sai ou quando a tarefa deixa de precisar dele, e o pedido, quando é aceito. A guarda do aviso é a da central: 30 dias da data dele, visto ou não.

## Consequências

- Quando a SPEC-035 entrar na `dev`, a classe Gerenciamento de Tarefas do ADR-019 ganha `TASK_TEAM_NOT_MANAGER` (403) e a terceira exceção do "Detalhe do 403". O ADR-046 e o ADR-047 ganham a linha "Revisão" apontando para este ADR. As três alterações entram no PR do plano da SPEC-038, junto com o contrato de Gerenciamento de Tarefas.
- A rota interna do item 2 é `getOrganizationalManagerUnits` (`GET /organizational-managers/managed-units`), de Estrutura Organizacional, só para `gerenciamento-de-tarefas`. Ela fica separada da `getUserManagedUnits` da SPEC-002, do Serviço de Arquivos, porque as regras são outras: aquela devolve as responsabilidades diretas da pessoa, inclusive as adicionais, e esta, o gestor organizacional pelas `RN-ORG-113` a `RN-ORG-116`. A implementação espera o merge da SPEC-013 e da SPEC-009.
- Cada abertura do painel faz duas consultas síncronas a outros serviços. O plano da SPEC-038 mede a latência contra o SC-001 dela (3 segundos).
- Pela `DEC-093`, o principal da propriedade vê no painel as tarefas do responsável principal de cada setor. Na inativação ([ADR-046](ADR-046-guarda-e-troca-automatica-de-responsavel-das-tarefas.md)), a tarefa do principal do setor que ainda consta na lista do setor passa ao principal da propriedade; se a saída dele da lista já foi aplicada, vale o gestor vigente do par. A regra está nas `RN-ORG-114` e `RN-ORG-115`. Para desfazer, basta tirar `sectorManagers` de `getOrganizationalManagerUnits` e o `userId` de `resolveOrganizationalManager`.
- Os avisos não servem de histórico: 30 dias depois, a pessoa não os vê mais. O histórico funcional da tarefa ([ADR-029](ADR-029-historico-funcional-separado-da-auditoria.md)) continua com o que aconteceu com ela.
- O aviso não visto de uma tarefa ainda aberta some depois de 30 dias, e com ele a marca de novo. A tarefa continua na lista e nos atrasos.
- Para desfazer a leitura pelo gestor, basta tirar o papel de leitura no servidor. Para trocar a recusa do painel por 403 `FORBIDDEN` com permissão própria, é preciso criar a permissão, concedê-la aos perfis e mudar o contrato. Os avisos já apagados não voltam.

## Alternativas consideradas

| Alternativa | Por que não |
| --- | --- |
| Permissão própria do painel, como `tasks.team.read` | Obrigaria a conceder a permissão em todos os perfis e ainda assim conferir quem é gestor. O ADR-047 e a `DEC-023` q2 já dizem quem vê |
| Conferir o gestor pela propriedade e pelo setor guardados na tarefa | O painel e o detalhe poderiam discordar por até 15 minutos depois de uma transferência, e a pessoa transferida continuaria visível ao gestor antigo |
| 404 para quem não é gestor e pede o painel | O painel não é um recurso de outra pessoa a esconder, e o aplicativo precisa distinguir "sem equipe" de "não encontrado" para mostrar o TAR 38.06 |
| 403 `FORBIDDEN` sem `requiredPermission` | Contraria o "Detalhe do 403" do ADR-019 sem registrar a exceção |
| Tabela de avisos no Serviço de Tarefas, com o visto, e a central ligada a ela (a decisão de 2026-12-10) | O estado de lido ficaria em dois lugares, e ler pela central ou pelo módulo precisaria de uma chamada entre serviços em cada sentido. Contraria o FR-001 da SPEC-040 |
| Guardar os avisos pelos 5 anos da tarefa | O aviso não tem uso depois de visto, e guardar por 5 anos quem viu o quê e quando não tem finalidade (minimização da LGPD) |

## Referências

- [ADR-046 — Guarda e troca automática de responsável das tarefas](ADR-046-guarda-e-troca-automatica-de-responsavel-das-tarefas.md);
- [ADR-047 — Quem atribui e quem vê tarefas](ADR-047-quem-atribui-e-quem-ve-tarefas.md);
- [ADR-019 — Respostas de autorização](ADR-019-respostas-autorizacao.md);
- [ADR-031 — Autenticação entre serviços e rotas internas](ADR-031-autenticacao-entre-servicos-e-rotas-internas.md);
- [ADR-060 — Push do aplicativo por FCM e APNs e central de avisos, no Serviço de Notificações](ADR-060-push-do-aplicativo-por-fcm-e-apns.md);
- [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md), `RN-ORG-113` a `RN-ORG-116`;
- SPEC-040 — Notificações do SURA (PR #212), SPEC-037 — Prazos e avisos (PR #179), SPEC-038 — Painel da equipe (PR #180) e SPEC-039 — Busca e filtros de tarefas (PR #181).
