# Registros de decisões arquiteturais

Use ADRs para decisões técnicas importantes, difíceis de reverter ou que afetam
várias partes do aplicativo. Não use um ADR para cada alteração de código.

## Formato

Crie arquivos numerados, por exemplo:

```text
0001-protecao-de-rotas.md
0002-estrategia-de-refresh-de-token.md
```

Modelo:

```markdown
# ADR 0001 — Título

- Status: proposta | aceita | substituída | rejeitada
- Data: AAAA-MM-DD
- Responsáveis: nomes ou time

## Contexto

Qual problema ou restrição motivou a decisão.

## Decisão

O que foi decidido.

## Alternativas consideradas

Opções relevantes e por que não foram escolhidas.

## Consequências

Benefícios, custos, riscos e trabalho futuro.
```

## Decisões que merecem ADR

- proteção de rotas durante a restauração da sessão;
- armazenamento da sessão na web;
- refresh e revogação de tokens;
- deep links para redefinição de senha;
- migração ou verificação gradual de JSX para TypeScript;
- integração do canal de suporte;
- estratégia de builds e atualizações OTA.

## Índice

Ainda não há decisões formalmente registradas.
