---
tipo: adr
status: rascunho
identificador: ADR-018
decisao: proposto
modulo: estrutura-organizacional
area: arquitetura
atualizado_em: 2026-09-23
aprovado_por:
aprovado_em:
tags:
  - tipo/adr
  - status/rascunho
  - decisao/proposto
  - modulo/estrutura-organizacional
  - area/arquitetura
---

# ADR-018 — Exportação CSV direta e localizada

| Campo | Valor |
|---|---|
| Status | Proposto |
| Data | 2026-09-23 |
| Decisores | Eduardo Kipper |

## Contexto

O mock devolve o CSV dentro de um JSON. Esse formato aumenta o corpo, exige conversão no cliente e não representa um download HTTP convencional. O relatório é destinado a usuários em português do Brasil, que o abrem no Excel.

## Decisão

### Resposta

`GET /sectors/report` responde diretamente com `text/csv; charset=utf-8`, acompanhado de `Content-Disposition`.

As respostas de **erro** continuam usando o envelope JSON, conforme o [ADR-011](../../../docs/02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md); apenas a resposta de sucesso é CSV.

### Formato do arquivo

| Item | Valor |
|---|---|
| Separador de coluna | Ponto e vírgula |
| Codificação | UTF-8 **com** marca de ordem de byte |
| Aspas | Duplas, com duplicação interna |
| Data | `dd/MM/aaaa` |
| Separador decimal | Vírgula |
| Cabeçalhos e valores | Traduzidos para português do Brasil |

A marca de ordem de byte é o que faz o Excel em português ler os acentos corretamente ao abrir o arquivo com duplo clique. Sem ela, `charset=utf-8` não garante a leitura correta nessa configuração — e o ponto e vírgula é o que impede que a vírgula decimal quebre as colunas.

### Autenticação do download

O aplicativo faz a requisição normalmente, com o cabeçalho `Authorization`, recebe o `text/csv` e entrega o arquivo ao usuário a partir da resposta. **Não há navegação direta do navegador para a rota.**

Assim nenhum token trafega em URL, nada aparece em log de borda, e o endpoint continua idêntico aos demais em autenticação.

### Permissão e auditoria

A permissão exigida é `structures.sectors.read`.

A exportação **gera evento de auditoria** registrando quem exportou, quando, quais filtros aplicou e quantas linhas levou. Exportação é saída de dado organizacional em massa, e as diretrizes de LGPD da [seção 7 do HLD geral do SURA](../../../docs/02-arquitetura/hld/hld-geral-sura.md#7-segurança-e-lgpd) pedem rastro dos eventos críticos. O evento entra na categoria de segurança do [ADR-008](../../../docs/02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md).

## Consequências

- O arquivo abre direto no Excel em português, sem etapa de importação e sem acento quebrado;
- evita transportar conteúdo textual dentro de JSON e a conversão correspondente no cliente;
- o cliente HTTP do aplicativo precisa aceitar respostas não JSON e salvar o arquivo a partir do corpo recebido;
- não é possível gerar um link de download clicável que funcione sem o aplicativo, já que não há navegação direta autenticada;
- a localização fica vinculada ao relatório, e não aos valores canônicos da API. Outro idioma exigirá nova estratégia;
- a marca de ordem de byte incomoda alguns processadores de texto e alguns scripts, que passam a precisar removê-la. É o preço de priorizar o Excel em português, que é o consumidor real;
- o evento de auditoria registra os filtros aplicados, que podem conter identificadores. Eles entram na retenção de cinco anos do ADR-008;
- o `PRECONDITION_REQUIRED` e o `PRECONDITION_FAILED` não se aplicam aqui: a exportação é leitura.

## Alternativas consideradas

Sobre a resposta:

- **CSV dentro de JSON:** rejeitada pela sobrecarga e pelo tratamento artificial no cliente;
- **URL temporária, com geração assíncrona:** adiada por não haver necessidade de processamento assíncrono definida; reaproveitaria o [ADR-003](../../../docs/02-arquitetura/adrs/ADR-003-armazenamento-de-arquivos-no-amazon-s3.md), ao custo de transformar uma exportação simples em fluxo com armazenamento e limpeza.

Sobre o formato:

- **UTF-8 sem marca de ordem de byte, com datas ISO:** mais limpo para processamento por script, rejeitado por exibir acento quebrado ao abrir direto no Excel em português;
- **Vírgula como separador:** rejeitada por jogar a linha inteira numa única coluna no Excel em português, que é o problema de origem;
- **Tabulação como separador:** preterida por deixar de ser um CSV no sentido usual, confundindo quem recebe o arquivo pela extensão.

Sobre a autenticação:

- **Token de download de uso único na URL:** habilitaria o clique direto em link, e foi rejeitada por colocar credencial na URL, que costuma ser registrada em log de borda;
- **Cookie de sessão:** rejeitada por introduzir um segundo mecanismo de autenticação no SURA, com a superfície de CSRF que vem junto;
- **URL assinada pelo Serviço de Arquivos:** rejeitada por transformar uma exportação simples em fluxo com armazenamento, ciclo de vida e limpeza.

Sobre a auditoria:

- **Não auditar, por ser leitura:** rejeitada por deixar sem rastro a operação que mais facilita levar dado para fora;
- **Auditar apenas o fato, sem filtros nem volume:** rejeitada por não permitir reconstruir o que saiu;
- **Auditar e limitar a frequência por usuário:** preterida por poder barrar uso legítimo em fechamento de mês.

## Critérios de revisão

Reavaliar a marca de ordem de byte se o arquivo passar a ser consumido majoritariamente por scripts e não por pessoas. Reavaliar a entrega direta se o relatório crescer a ponto de exigir geração assíncrona.

## Referências

- [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml), operação `exportSectorsReport`;
- [Convenções dos contratos OpenAPI](../../../docs/04-contratos/openapi/README.md);
- [ADR-008 — Retenção e integridade da auditoria](../../../docs/02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md);
- [ADR-011 — Validação HTTP 400 segura e estrita](../../../docs/02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md);
- [ADR-019 — Respostas e erros de autorização](../../../docs/02-arquitetura/adrs/ADR-019-respostas-autorizacao.md);
- [HLD geral do SURA, seção 7](../../../docs/02-arquitetura/hld/hld-geral-sura.md#7-segurança-e-lgpd).

---

**Área:** [Arquitetura](../../../docs/00-governanca/areas/area-arquitetura.md) · **Módulo:** [Estrutura Organizacional](../../../docs/00-governanca/areas/modulo-estrutura-organizacional.md)
