# Plano de implementação: [FUNCIONALIDADE]

**Chave**: SPEC-[NNN] | **Data**: [DATA] | **Spec**: [spec.md](spec.md) | **Mapa do grupo**: [link, ou "spec sozinha"]

<!--
  Este arquivo é do Tech Lead. Escreva em português do Brasil. As decisões de "como"
  ficam aqui; o "o quê" fica no spec.md. Correção na especificação vai neste mesmo PR.

  Saída esperada da skill, no SURA:
  - research.md: só quando a comparação de alternativas não couber em "Decisões técnicas".
  - data-model.md: só quando os dados não couberem na seção "Dados".
  - contracts/ e quickstart.md: NÃO crie. O contrato oficial fica em docs/04-contratos/.
-->

## Resumo

[Até 5 linhas: o que será feito e a abordagem.]

## Donos e dependências

<!--
  Venha do mapa do grupo. Cada dado, rota, evento e peça de tela tem UMA spec dona.
  A dependência aponta para a PARTE (SPEC-022-4), e não para a spec inteira. Se este
  plano descobriu algo novo, corrija o mapa neste mesmo PR.
-->

| Dado, rota, evento ou peça de tela | Dona | Parte que entrega |
| --- | --- | --- |
| [o que esta spec cria] | Esta spec | SPEC-[NNN]-4 |
| [o que esta spec usa] | SPEC-022 | SPEC-022-4 |

## Contratos

<!--
  Altere o contrato de docs/04-contratos/ neste PR, com a marca x-sura-status, conforme
  "Contrato antes do código" em docs/04-contratos/openapi/README.md.
-->

- [arquivo do contrato]: [rota, campo ou evento que muda, em uma linha cada]

## Dados

<!--
  Só o que será gravado e não está no contrato: limites, obrigatoriedade, unicidade e
  mudança de estado. Se não couber numa tela, crie o data-model.md e deixe aqui o link.
-->

| Entidade | Campos e limites | Quem grava |
| --- | --- | --- |
| [Entidade] | [campo: tipo, limite, obrigatório] | [serviço] |

## Decisões técnicas

<!--
  Só o que alguém poderia ter feito de outro jeito. Decisão de mão única vira ADR em
  docs/02-arquitetura/adrs/, neste mesmo PR, e aqui fica o link.
-->

| Decisão | Motivo | Como desfazer |
| --- | --- | --- |
| **D1**: [decisão] | [motivo] | [como desfazer, ou link do ADR] |

## Contexto técnico

<!--
  Só o que foge do padrão do repositório, que está na constituição: linguagem,
  dependência nova, meta de desempenho, volume de dados, migração de dado existente.
-->

- **Partes do repositório**: [por exemplo: services/chat-api e apps/mobile]
- **Migração**: [o que muda no banco e o que acontece com o dado já salvo, ou "nenhuma"]
- **Risco alto**: [login, sessão, permissão, dado pessoal ou exclusão que esta spec toca, ou "nenhum"]

## Verificação da constituição

*BLOQUEIO: precisa passar antes do `/speckit-tasks`.*

[Uma linha por princípio que esta spec toca, com "atende" ou com a violação.]

## Estrutura do código

```text
[Só os arquivos e as pastas que serão criados ou alterados, com os caminhos reais]
```

## Acompanhamento de complexidade

> **Preencha só se a verificação da constituição tiver violação a justificar.**

| Violação | Por que é necessária | Alternativa mais simples descartada porque |
| --- | --- | --- |
| [violação] | [necessidade] | [motivo] |
