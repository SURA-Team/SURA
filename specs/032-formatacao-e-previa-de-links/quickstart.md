# Guia de validação: Formatação em markdown e prévia de links

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-10

Roteiro para conferir a entrega de ponta a ponta no ambiente local (ADR-022). Os formatos estão no [Contrato OpenAPI de Chat](../../docs/04-contratos/openapi/chat.openapi.yaml); as tabelas e a configuração, no [modelo de dados](data-model.md); os valores das proteções, na [pesquisa, R6](research.md#r6-proteções-da-busca).

## Pré-requisitos

- A SPEC-024 nesta branch (empilhada) ou já na `dev`, e a `dev` trazida.
- Ambiente local no ar, com o `chat-api` e o gateway local: `docker compose -f infra/compose/docker-compose.yml up -d`. O contêiner do `chat-api` precisa de saída para a internet para os cenários com páginas públicas.
- Dois colaboradores ativos, A e B, num grupo, e o aplicativo em dois aparelhos ou emuladores.

## Verificações automatizadas

```bash
python -m ruff check services/chat-api/src services/chat-api/tests
python -m pytest services/chat-api
npm --prefix apps/mobile run lint
npm --prefix apps/mobile run test
npx --yes @redocly/cli@latest lint docs/04-contratos/openapi/chat.openapi.yaml
```

Esperado: tudo verde, inclusive os casos comuns do dialeto (`services/chat-api/tests/fixtures/markdown_cases.json`) nos dois lados, os testes de segurança da busca (endereços bloqueados, redirecionamento para endereço interno, *DNS rebinding*) e os de integração com o servidor HTTP local.

## Cenários manuais

| # | Passo | Esperado | Cobre |
| --- | --- | --- | --- |
| 1 | A envia `**negrito** _itálico_ ~~tachado~~ \`código\`` | B vê os quatro formatos, sem os símbolos (CHAT 32.01) | US1.1, SC-001 |
| 2 | A envia três linhas começando por `- ` e três por `1. ` | B vê duas listas | US1.2 |
| 3 | A envia `veja www.exemplo.com.br` e B toca no link | Abre no navegador do sistema | US1.3 |
| 4 | A seleciona uma palavra e usa cada botão de formatação | A marcação aparece no texto, e a mensagem chega formatada (CHAT 32.02 e 32.03) | FR-001a |
| 5 | A envia `# título`, `> citação`, uma tabela e `5 * 3` | Tudo aparece como foi escrito | US1.4, US1.5 |
| 6 | A envia `<script>alert(1)</script>` e `[clique](javascript:alert(1))` | Aparecem como texto; nada é executado e nada vira link | US1.6, SC-002 |
| 7 | B olha a lista de conversas depois do envio do passo 1 | A última mensagem aparece sem os símbolos (CHAT 32.04) | US1.7 |
| 8 | A escreve um link de página pública | "Carregando" e depois a prévia com título, descrição e imagem, em até 3 segundos; enviada, B vê a mesma prévia (CHAT 32.05 a 32.07) | US2.1, SC-003 (anotar o tempo de 10 pedidos no PR) |
| 9 | A escreve um link de página que não existe ou sem os dados | Só o link, sem erro, e o envio funciona (CHAT 32.08) | US2.2 |
| 10 | A chama `createLinkPreview` com `http://127.0.0.1:8040/`, `http://169.254.169.254/`, `http://10.0.0.1/` e o endereço do gateway local | `status: unavailable` em todos; o log `chat_link_preview_fetch` mostra `blocked`, sem o endereço; nenhuma conexão sai | US2.3, SC-004 |
| 11 | A remove a prévia antes de enviar | A mensagem chega só com o link (CHAT 32.06) | US2.4 |
| 12 | A escreve um texto com dois links | Só o primeiro ganha prévia | US2.6 |
| 13 | A desliga a rede e escreve um link | A formatação aparece; a prévia não é pedida (CHAT 32.09) | Estado sem conexão |
| 14 | `CHAT_LINK_PREVIEW_ENABLED=false` e o passo 8 de novo | Só o link; as mensagens já enviadas continuam com o link | Desfazer do ADR-051 |
