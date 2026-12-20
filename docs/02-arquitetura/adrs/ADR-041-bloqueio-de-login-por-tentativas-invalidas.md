---
tipo: adr
status: aprovado
identificador: ADR-041
decisao: aceito
modulo: autenticacao-e-acessos
area: arquitetura
atualizado_em: 2026-11-27
tags:
  - tipo/adr
  - status/aprovado
  - decisao/aceito
  - modulo/autenticacao-e-acessos
  - area/arquitetura
---

# ADR-041 — Bloqueio de login por tentativas inválidas

| Campo | Valor |
| --- | --- |
| Status | Aceito |
| Data | 2026-11-27 |
| Decisores | Eduardo Kipper, nos esclarecimentos da SPEC-003 (comportamento e valores), e Tech Lead, no plano da SPEC-003 (desenho técnico) |
| Decisão no Suricato | Não há. As respostas estão na seção "Esclarecimentos", sessão 2026-11-27, do [spec.md da SPEC-003](../../../specs/003-limite-de-requisicoes/spec.md#esclarecimentos) |

## Contexto

`RF-AUTH-06` exige bloquear temporariamente o login depois de tentativas inválidas consecutivas, mas [RN-AUTH-14 e RN-AUTH-15](../../03-modulos/autenticacao-e-acessos/regras-de-negocio.md#bloqueio-por-tentativas-inválidas) deixavam pendentes o número de tentativas, a contagem, a duração e a forma de recuperação. O [ADR-009](ADR-009-redis-para-limite-de-requisicoes-e-cache.md) entregou esse bloqueio à Auth API, porque o gateway não enxerga a identidade. Hoje só existe o limite de volume por rota (FEAT-AUTH-007).

A decisão é de mão única pelo [ADR-032](ADR-032-quem-decide-e-como-se-aprova.md): toca em autenticação e muda o que a pessoa consegue fazer ao entrar no SURA. Qualquer pessoa que saiba o e-mail de um colaborador pode bloquear a conta dele de propósito, então a forma de sair do bloqueio faz parte da decisão.

## Decisão

1. **Bloqueio:** 5 recusas de login consecutivas por credencial (`AUTH_LOGIN_FAILED`) para o mesmo e-mail normalizado, vindas de qualquer origem e atendidas por qualquer instância, bloqueiam o login desse e-mail por 5 minutos.
2. **Contagem:** é zerada pelo login bem-sucedido, pelo fim do bloqueio, por 15 minutos sem nova recusa e pela redefinição de senha concluída. Contam também os e-mails não cadastrados, para que a resposta seja igual para todos (`RNF-SEG-07`).
3. **Resposta:** durante o bloqueio, o login responde HTTP 429 com `AUTH_RATE_LIMIT_EXCEEDED`, sem conferir a credencial, e o `Retry-After` traz os segundos que faltam. Não há código nem campo novo no contrato.
4. **Saída:** esperar os 5 minutos ou concluir a redefinição de senha do [ADR-014](ADR-014-recuperacao-senha-codigo-seis-digitos.md), que encerra o bloqueio na hora. Solicitar a redefinição ou errar o código não encerra o bloqueio. Não há desbloqueio manual por administrador.
5. **Aviso:** a pessoa recebe um e-mail avisando do bloqueio, com orientação para redefinir a senha, no máximo um por hora por conta. O e-mail não leva senha, token nem código, e sai depois da resposta, para não revelar pelo tempo de resposta se a conta existe. E-mail não cadastrado e usuário em situação que impede iniciar sessão (`RN-AUTH-01`) não geram aviso.
6. **Estado:** os contadores e o bloqueio ficam no Redis da Auth API, chaveados pela impressão digital SHA-256 do e-mail, nunca pelo e-mail, e com expiração. A tentativa é reservada de forma atômica antes de conferir a credencial, e a reserva com a contagem já em 5 é recusada sem somar, para que requisições simultâneas não passem de 5 e recusas seguidas não estendam o prazo. Com o Redis indisponível, o login é impedido com HTTP 503 `AUTH_RATE_LIMIT_UNAVAILABLE` (ADR-009).
7. **Auditoria:** o bloqueio grava `loginBlocked` (RN-AUTH-17), e o desbloqueio grava `loginUnblocked` com o motivo `passwordReset` ou `expired` (RN-AUTH-18), sem e-mail em claro. O desbloqueio por expiração é gravado na primeira tentativa de login da conta depois do fim, porque o Redis gerenciado não garante aviso da expiração de uma chave. O `blockedUntil` do `loginBlocked` registra o fim previsto.

## Consequências

- O login passa a ter um estado por conta no Redis, e o Redis se torna ainda mais crítico: fora do ar, ninguém entra (já valia pelo ADR-009).
- Um terceiro pode manter uma conta bloqueada errando a senha a cada 5 minutos. A pessoa sai pela redefinição de senha, que exige acesso ao próprio e-mail, e recebe no máximo um aviso por hora.
- O aviso ao suporte (`RF-AUTH-13`, `RN-AUTH-19`) fica para uma spec futura, com um canal de administradores no Chat do SURA.
- Um desbloqueio por expiração sem tentativa de login depois dele não gera `loginUnblocked`, e a trilha fica com o `blockedUntil` do bloqueio.
- Os valores ficam configuráveis por ambiente; mudar o comportamento descrito aqui exige novo ADR.

## Alternativas consideradas

- **5 tentativas e 15 minutos, 10 tentativas e 15 minutos, ou bloqueio progressivo até 1 hora:** preteridos. Um bloqueio mais longo aumenta o estrago do bloqueio feito de propósito e os chamados ao suporte, e o limite por rota, o limite por origem no gateway e a política de senha do [ADR-006](ADR-006-protecao-e-armazenamento-de-senhas.md) já seguram a adivinhação.
- **Contagem que nunca expira:** preterida, porque erros espalhados ao longo de semanas acabariam bloqueando a pessoa legítima.
- **Desbloqueio manual por administrador:** preterido por exigir tela e permissão novas, sem resolver o caso fora do horário do suporte.
- **Bloqueio pela combinação de conta e origem:** rejeitado, porque deixaria passar a adivinhação distribuída entre muitas origens.
- **Bloqueio no PostgreSQL:** rejeitado, porque o estado expira em minutos e o ADR-009 já pôs esses contadores no Redis.

## Referências

- [spec.md da SPEC-003](../../../specs/003-limite-de-requisicoes/spec.md) e [plan.md da SPEC-003](../../../specs/003-limite-de-requisicoes/plan.md)
- [ADR-009 — Redis para limite de requisições e cache](ADR-009-redis-para-limite-de-requisicoes-e-cache.md)
- [ADR-014 — Recuperação de senha com código de seis dígitos](ADR-014-recuperacao-senha-codigo-seis-digitos.md)
- [Regras de negócio de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/regras-de-negocio.md), `RN-AUTH-14` a `RN-AUTH-19`
- [Contrato OpenAPI de Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml), operações `login` e `resetPassword`
