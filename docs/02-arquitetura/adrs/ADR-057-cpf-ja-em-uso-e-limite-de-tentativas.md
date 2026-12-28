---
tipo: adr
status: aprovado
identificador: ADR-057
decisao: aceito
modulo: usuarios
area: arquitetura
atualizado_em: 2026-12-09
tags:
  - tipo/adr
  - status/aprovado
  - decisao/aceito
  - modulo/usuarios
  - area/arquitetura
---

# ADR-057 — CPF já em uso no autocadastro e limite de tentativas

| Campo | Valor |
| --- | --- |
| Status | Aceito |
| Data | 2026-12-09 |
| Decisores | Tech Lead |
| Decisão no Suricato | Resposta do Tech Lead de 2026-12-09 à brecha T12 do planejamento da SPEC-017. Sem id próprio na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes) |

## Contexto

No autocadastro do primeiro acesso, `completeMyRegistration` recusa o CPF já cadastrado em outro usuário com HTTP 409 e o código `USER_CPF_ALREADY_IN_USE` ([Contrato OpenAPI de Usuários](../../04-contratos/openapi/usuarios.openapi.yaml)). A SPEC-017 — Autocadastro no primeiro acesso (PR #197) mostra a mensagem "Este CPF já tem uma conta na rede." (frame USR 17.05).

A resposta diz a quem chama que aquele CPF pertence a alguém do SURA. Quem está em `registration_pending` (um convidado que já trocou a senha temporária) pode repetir a chamada com outros CPFs e descobrir quais estão cadastrados. Hoje não há limite de tentativas nessa operação. O [ADR-009 — Redis para limite de requisições e cache](ADR-009-redis-para-limite-de-requisicoes-e-cache.md) põe o limite por volume no gateway e o limite por identidade no serviço que conhece a identidade, mas cobre só as operações da Auth API.

A decisão é de mão única, na dúvida, pelo [ADR-032 — Quem decide e como se aprova](ADR-032-quem-decide-e-como-se-aprova.md): toca em segurança e em LGPD, porque a resposta revela a existência de um dado pessoal.

## Decisão

1. **A mensagem fica.** `completeMyRegistration` continua recusando o CPF já cadastrado com `USER_CPF_ALREADY_IN_USE`, e o aplicativo mostra a mensagem do frame USR 17.05. A resposta não diz a quem o CPF pertence nem a situação dessa pessoa.
2. **Limite por usuário.** O Serviço de Usuários conta, por usuário, as recusas por `USER_CPF_ALREADY_IN_USE`. Com 5 recusas em 24 horas, as chamadas seguintes de `completeMyRegistration` desse usuário são recusadas com HTTP 429 e um código próprio de limite (nome no `plan.md` da SPEC-017), antes de consultar o CPF, até completar 24 horas da primeira recusa contada. O limite segue a divisão do ADR-009: o gateway limita o volume por origem, e o serviço que conhece a identidade limita por ela.
3. **Onde o contador fica.** No banco do Serviço de Usuários ([ADR-001 — Persistência por microsserviço](ADR-001-persistencia-por-microsservico.md)), junto do usuário. A operação só existe para quem está em `registration_pending`, com poucas chamadas por pessoa, e por isso não precisa do Redis. Se o contador não puder ser lido ou gravado, a operação é recusada (*fail closed*), como no ADR-009.
4. **Registro.** Cada recusa por CPF em uso e cada recusa pelo limite geram evento de auditoria ([ADR-008 — Retenção e integridade da auditoria](ADR-008-retencao-e-integridade-da-auditoria.md)) com o usuário e o horário, sem o CPF em texto claro.

## Consequências

- O contrato de `completeMyRegistration` ganha a resposta 429, com o código do limite, no `plan.md` da SPEC-017, antes do código. É acréscimo: as respostas atuais não mudam.
- A tela do limite atingido não tem frame. O estado e o texto são pedidos à UX/UI no plano da SPEC-017.
- Uma pessoa que erra o próprio CPF ou que de fato já tem conta pode esgotar as tentativas e esperar até 24 horas.
- Quem quiser descobrir CPFs fica limitado a 5 por convite em 24 horas, e só enquanto não concluir o autocadastro. Cada tentativa fica na auditoria.
- `updateMyProfile` não altera o CPF, e por isso não precisa do limite.
- Para desfazer, retira-se o contador e a resposta 429. Os eventos de auditoria já gravados permanecem.

## Alternativas consideradas

| Alternativa | Por que não |
| --- | --- |
| Resposta neutra, sem dizer que o CPF está em uso | A pessoa que já tem conta não saberia por que o cadastro falhou. A mensagem já estava decidida no contrato e no frame USR 17.05, e o Tech Lead a manteve |
| Manter a mensagem sem limite | Deixa a enumeração de CPFs sem barreira, contra a constituição, princípio IV |
| Contador no Redis do ADR-009 | O Serviço de Usuários passaria a depender do Redis só para esta operação, de volume baixo (constituição, princípio IX) |

## Referências

- [ADR-009 — Redis para limite de requisições e cache](ADR-009-redis-para-limite-de-requisicoes-e-cache.md);
- [ADR-026 — Convite e credencial temporária](ADR-026-convite-e-credencial-temporaria.md), sobre a situação `cadastro pendente`;
- [FEAT-USER-013 — Autocadastro no primeiro acesso](../../03-modulos/usuarios/features/feat-user-013-autocadastro-no-primeiro-acesso.md);
- [Contrato OpenAPI de Usuários](../../04-contratos/openapi/usuarios.openapi.yaml), `completeMyRegistration` e `USER_CPF_ALREADY_IN_USE`.
