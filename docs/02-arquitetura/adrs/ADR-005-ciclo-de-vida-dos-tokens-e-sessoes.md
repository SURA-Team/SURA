# ADR-005 — Ciclo de vida dos tokens e sessões

- Status: Proposto
- Data: 2026-09-21

> **PENDENTE:** definir os responsáveis pela decisão.

## Contexto

O HLD define autenticação própria com access tokens JWT de curta duração e refresh tokens controlados pelo servidor. O documento legado do módulo propõe access token com 15 minutos, refresh token com 1 hora e vínculo com usuário e sessão, mas deixa em aberto rotação, vínculo com dispositivo, revogação e tratamento de comprometimento.

Essas escolhas afetam segurança, experiência, armazenamento de sessões, validação no API Gateway e nos serviços e capacidade de encerrar acessos.

## Decisão

> **PENDENTE:** aprovar conjuntamente:
>
> - duração do access token e do refresh token;
> - conteúdo mínimo do access token e origem das informações de autorização;
> - rotação a cada uso e detecção de reutilização;
> - vínculo e escopo da revogação por usuário, sessão ou dispositivo;
> - algoritmo de assinatura e rotação de chaves;
> - comportamento quando perfil, permissões ou situação do usuário mudarem.

Enquanto o ADR não for aceito, os valores de 15 minutos e 1 hora permanecem apenas como propostas do documento legado e não devem ser tratados como contrato.

## Consequências

> **PENDENTE:** registrar as consequências da decisão aprovada. Até lá, os contratos técnicos de emissão, renovação e revogação de tokens não devem ser finalizados.

## Alternativas consideradas

> **PENDENTE:** registrar somente as alternativas efetivamente avaliadas pelos responsáveis pela decisão.

## Referências

- [HLD geral do SURA](../hld/hld-geral-sura.md)
- [Overview de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/README.md)
- [Requisitos funcionais](../../03-modulos/autenticacao-e-acessos/requisitos-funcionais.md)
- [Requisitos não funcionais](../requisitos-nao-funcionais/autenticacao-e-acessos.md)
- [ADR-007 — Modelo de autorização](ADR-007-modelo-de-autorizacao.md)
