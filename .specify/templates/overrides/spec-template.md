# Especificação da funcionalidade: [NOME DA FUNCIONALIDADE]

**Chave**: SPEC-[NNN] | **Grupo**: [nome do grupo, ou "sozinha"] | **Criada em**: [DATA]

**Entrada**: descrição de quem pediu: "$ARGUMENTS"

<!--
  Este arquivo é de PO e tem ATÉ 2 PÁGINAS. Escreva em português do Brasil, com
  frases curtas, o quê e o porquê. Sem detalhe técnico: rota, tabela e arquitetura
  ficam no plan.md.

  - Apague os comentários e as linhas de exemplo antes de terminar.
  - Seção que não se aplica sai do arquivo; não escreva "N/A".
  - Confira a qualidade da spec, mas NÃO crie o arquivo checklists/requirements.md.
  - Dúvida que muda o escopo vira [NEEDS CLARIFICATION: pergunta], no máximo 3, com a
    resposta que você recomenda. O resto vira premissa.
-->

## Problema *(obrigatório)*

[Até 5 linhas: quem tem o problema, o que acontece hoje e o que passa a acontecer.]

**O que já existe**: [links para a página do módulo, a regra (`RN-…`), o ADR ou a spec que descreve o comportamento atual. Escreva aqui só o que muda.]

## Regras *(obrigatório)*

<!--
  Uma regra por linha, que dê para testar. FR-001 vale só dentro desta spec; regra do
  acervo é citada pelo identificador dela, sem copiar.
-->

- **FR-001**: O sistema DEVE [comportamento].
- **FR-002**: Só [quem] pode [ação].

## Histórias de usuário *(obrigatório)*

<!--
  Cada história é uma jornada que funciona sozinha e vira uma parte do app. Comece
  pela que entrega mais valor. História que precisa de outra spec fica na spec que
  entra por último.
-->

### História de usuário 1 - [Título curto] (Prioridade: P1)

[Uma ou duas linhas: quem faz, o que faz e o que ganha com isso.]

**Teste independente**: [como alguém confere esta história sozinha, em uma linha]

**Cenários de aceite**:

1. **Dado** [estado inicial], **quando** [ação], **então** [resultado]
2. **Dado** [estado inicial], **quando** [ação que dá errado], **então** [resultado]

### História de usuário 2 - [Título curto] (Prioridade: P2)

[...]

### Casos de borda

- [O que acontece quando [limite, erro ou uso ao mesmo tempo]?]

## Telas *(obrigatório quando houver tela)*

<!--
  Em palavras: a designer desenha depois do plano. Não escreva cor, medida nem posição.
  Carregando, vazio, erro, sem conexão e sem permissão usam os componentes que já
  existem: cite um deles só se esta funcionalidade precisar de algo diferente.
-->

| Tela | O que mostra | O que a pessoa pode fazer | História |
| --- | --- | --- | --- |
| [Nome] | [dados, em palavras] | [ações, inclusive confirmar e cancelar] | US1 |

## Fora do escopo

- [O que alguém poderia esperar desta spec e não está nela.]

## Critérios de sucesso *(obrigatório)*

- **SC-001**: [resultado que dá para medir, sem citar tecnologia]

## Premissas

- [O que foi assumido porque a descrição não dizia. Premissa não é decisão.]
