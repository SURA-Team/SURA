---
tipo: adr
status: rascunho
identificador: ADR-011
decisao: proposto
area: arquitetura
atualizado_em: 2026-09-23
aprovado_por:
aprovado_em:
tags:
  - tipo/adr
  - status/rascunho
  - decisao/proposto
  - area/arquitetura
---

# ADR-011 — Validação HTTP 400 segura e estrita

| Campo | Valor |
|---|---|
| Status | Proposto |
| Data | 2026-09-23 |
| Decisores | Eduardo Kipper |

## Contexto

O FastAPI retorna HTTP 422 fora do envelope padrão e pode ecoar a entrada recebida, inclusive senhas, no campo `input` do erro. Campos desconhecidos no corpo são descartados silenciosamente.

Esse comportamento diverge do contrato esperado pelo aplicativo, cria risco de exposição de dado pessoal e de credencial em log e em relatório de erro, e permite que um filtro digitado errado passe despercebido devolvendo mais dados do que o solicitado.

## Decisão

### Resposta de validação

Toda falha de validação retorna **HTTP 400**, no envelope padrão, com o código `VALIDATION_ERROR`.

O erro identifica o campo recusado e a razão da recusa, e **nunca devolve o valor recebido**. A resposta de erro usa o envelope JSON mesmo quando a resposta de sucesso da operação não é JSON, conforme as [convenções dos contratos OpenAPI](../../../docs/04-contratos/openapi/README.md) e o [ADR-018](../../../docs/02-arquitetura/adrs/ADR-018-exportacao-csv-direta-localizada.md).

### Rejeição estrita

Campos desconhecidos são **rejeitados**, com o mesmo HTTP 400 e o mesmo código:

| Superfície | Comportamento |
|---|---|
| Corpo da requisição | Campo desconhecido rejeitado |
| Parâmetros de consulta | Parâmetro desconhecido rejeitado |
| Parâmetros de caminho | Definidos pela rota; não existe caso de desconhecido |

Um parâmetro de consulta ignorado em silêncio é o pior dos mundos: o cliente acredita ter aplicado um filtro, e o servidor devolve a coleção inteira. Rejeitar transforma isso em erro visível na primeira chamada.

### Evolução dentro da mesma versão

A rejeição estrita cria um risco: um cliente que envie um campo introduzido depois passa a receber HTTP 400 de um servidor mais antigo. A regra que resolve isso é de **ordem de implantação**, não de código:

- todo campo novo de entrada nasce **opcional**;
- o backend é implantado **antes** do cliente que envia o campo;
- acrescentar campo à resposta continua sendo mudança compatível e não exige nova versão.

Enquanto o cliente nunca estiver à frente do servidor, a rejeição estrita não quebra compatibilidade dentro de `/api/v1`.

## Consequências

- Nenhuma resposta de erro devolve senha, código de recuperação, token ou dado pessoal recebido, atendendo `RNF-LGPD-01` e `RNF-LGPD-05`;
- o frontend passa a ter tratamento uniforme: toda falha de validação é 400 com `VALIDATION_ERROR`, sem distinguir 400 de 422;
- erros de integração aparecem na primeira chamada, e não em produção, meses depois, como filtro que nunca funcionou;
- exige um handler global de exceções e schemas configurados para proibir campos extras — em Pydantic, `extra="forbid"`, e o equivalente para os parâmetros de consulta;
- testes e consumidores que esperavam HTTP 422 precisam ser alterados;
- a ordem de implantação passa a ser requisito do processo de entrega, e não recomendação: implantar cliente antes de backend quebra chamadas;
- parâmetros de rastreamento acrescentados por ferramentas externas à URL passam a gerar 400, o que precisa ser considerado ao montar links que apontem para a API.

## Alternativas consideradas

Sobre a resposta:

- **Manter o HTTP 422 do framework:** rejeitada pela inconsistência com o envelope e pela exposição do campo `input`;
- **Manter 422 apenas sem o `input`:** rejeitada por preservar dois códigos para a mesma classe de erro.

Sobre a rejeição:

- **Ignorar campos extras:** rejeitada por ocultar erro do consumidor, que é o comportamento atual;
- **Rejeitar só no corpo, tolerando a consulta:** rejeitada por manter o risco do filtro silenciosamente ignorado;
- **Rejeitar na consulta apenas em operações de escrita:** rejeitada por criar duas regras de validação no mesmo contrato e obrigar a classificar cada operação;
- **Tolerar e registrar em log:** rejeitada porque o erro só seria descoberto por quem estivesse lendo log.

Sobre a evolução dentro da versão:

- **Exigir nova versão pública a cada campo novo:** rejeitada por multiplicar versões por mudanças que são compatíveis na prática;
- **Janela de tolerância por prazo:** rejeitada por reintroduzir, em janelas, o descarte silencioso que esta decisão elimina;
- **Declarar campos reservados no contrato:** rejeitada por exigir prever no contrato o que ainda não foi especificado.

## Critérios de revisão

Reavaliar se o SURA passar a ter consumidores externos sobre os quais a equipe não controle a ordem de implantação, situação em que a regra de backend primeiro deixa de ser suficiente.

## Referências

- [Convenções dos contratos OpenAPI](../../../docs/04-contratos/openapi/README.md);
- [Requisitos não funcionais de Autenticação e Acessos](../../../docs/02-arquitetura/requisitos-nao-funcionais/autenticacao-e-acessos.md), `RNF-LGPD-01` e `RNF-LGPD-05`;
- [ADR-006 — Proteção e armazenamento de senhas](../../../docs/02-arquitetura/adrs/ADR-006-protecao-e-armazenamento-de-senhas.md), quanto às mensagens da política de senha;
- [ADR-012 — Versionamento público em /api/v1](ADR-012-versionamento-publico-api-v1.md);
- [ADR-018 — Exportação CSV direta e localizada](../../../docs/02-arquitetura/adrs/ADR-018-exportacao-csv-direta-localizada.md);
- [ADR-019 — Respostas e erros de autorização](ADR-019-respostas-autorizacao.md), quanto ao catálogo de códigos de erro.

---

**Área:** [Arquitetura](../../../docs/00-governanca/areas/area-arquitetura.md)
