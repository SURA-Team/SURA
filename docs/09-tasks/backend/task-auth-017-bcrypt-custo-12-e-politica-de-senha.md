---
tipo: task
status: aprovado
identificador: TASK-AUTH-017
execucao: concluida
modulo: autenticacao-e-acessos
area: backend
atualizado_em: 2026-10-22
aprovado_por: Guilherme Fischer
aprovado_em: 2026-10-22
tags:
  - tipo/task
  - status/aprovado
  - area/backend
  - modulo/autenticacao-e-acessos
  - execucao/concluida
---

# TASK-AUTH-017 — Aplicar bcrypt com custo 12 e a política de composição de senha

## Objetivo

Fixar `bcrypt` com fator de custo 12 como função de derivação de senha, rejeitar entradas superiores a 72 bytes em UTF-8, regravar hashes com custo defasado no login e aplicar a política de composição de quatro classes.

## Contexto

Módulo de Autenticação e Acessos. O [ADR-006 — Proteção e armazenamento de senhas](../../02-arquitetura/adrs/ADR-006-protecao-e-armazenamento-de-senhas.md) (status: Aceito) mantém `bcrypt` com custo 12, elimina a truncagem silenciosa após 72 bytes e substitui o máximo de 128 caracteres pelo limite de 72 bytes em UTF-8.

A exigência das quatro classes tende a aumentar o volume do fluxo de recuperação de senha, que passa a ser caminho comum e não excepcional.

## Escopo

- Gravar toda senha nova com `bcrypt` em custo 12;
- codificar cada entrada de senha em UTF-8 e rejeitá-la antes do `bcrypt` quando exceder 72 bytes;
- comparar, no login bem-sucedido, o custo do hash armazenado com o vigente, e regravar quando for menor;
- validar a composição da senha no cadastro, na alteração e na redefinição (exceto o cadastro, que não recebe senha; ver Fora do escopo);
- validar somente o limite de bytes, sem reaplicar a composição, durante o login;
- retornar erro de validação que identifique a regra não atendida sem devolver o valor recebido.

## Fora do escopo

- Bloqueio de reutilização de senhas anteriores, tratado pela fonte legada apenas como evolução futura e não decidido pelo ADR-006;
- lista de bloqueio de senhas comuns, alternativa avaliada e preterida pelo ADR-006;
- validação na interface, tratada na [TASK-AUTH-020](../../09-tasks/frontend/task-auth-020-remover-confirmacao-e-politica-de-senha-na-interface.md);
- o cadastro, porque o cadastro por convite não recebe senha (docs-sura#39). Por decisão de Eduardo Kipper em 2026-10-22, registrada na [revisão do docs-sura#145](https://github.com/SURA-Team/docs-sura/pull/145), o cadastro sai do critério dos 73 bytes.

## Regras e referências

- [ADR-006 — Proteção e armazenamento de senhas](../../02-arquitetura/adrs/ADR-006-protecao-e-armazenamento-de-senhas.md) (status: Aceito);
- [ADR-011 — Validação HTTP 400 segura e estrita](../../02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md), quanto a não devolver o valor recebido;
- [ADR-014 — Recuperação de senha com código de seis dígitos](../../02-arquitetura/adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md), quanto ao ponto em que a política é aplicada;
- [Contrato OpenAPI de Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml), cuja atualização do limite é tratada na [TASK-DOC-017](../../09-tasks/documentacao/task-doc-017-atualizar-contrato-openapi-autenticacao.md).

## Requisitos técnicos

| Regra | Valor |
|---|---|
| Função | `bcrypt` |
| Fator de custo | 12 |
| Tamanho mínimo | 8 caracteres |
| Tamanho máximo | 72 bytes após codificação UTF-8 |
| Classes obrigatórias | Maiúscula, minúscula, número e símbolo |

- O hash armazenado é o formato modular do `bcrypt`, que já carrega algoritmo, custo e salt;
- a regravação por custo defasado ocorre somente após a verificação bem-sucedida da senha, e é transparente ao usuário;
- nenhuma camada trunca a senha; entradas superiores a 72 bytes são recusadas antes da derivação ou verificação;
- uma falha da biblioteca por excesso de tamanho não pode escapar como HTTP 500; a validação deve ocorrer antes da chamada ao `bcrypt`;
- a validação da composição ocorre antes da derivação.

## Critérios de aceite

- [x] Uma senha nova é gravada com prefixo `$2b$12$`.
- [x] Um login bem-sucedido sobre hash com custo menor que 12 regrava a senha em custo 12, e o usuário não percebe diferença.
- [x] Um login bem-sucedido sobre hash já em custo 12 não regrava a senha.
- [x] Uma senha com 7 caracteres retorna HTTP 400 com `VALIDATION_ERROR`.
- [x] Uma senha de 10 caracteres sem símbolo retorna HTTP 400 com `VALIDATION_ERROR`.
- [x] Uma senha com exatamente 72 bytes em UTF-8, que atenda às demais regras aplicáveis, pode ser criada e autenticada.
- [x] Uma entrada com 73 bytes em UTF-8 retorna HTTP 400 com `VALIDATION_ERROR` no login, na alteração e na redefinição, sem invocar o `bcrypt`.
- [x] Duas entradas com os mesmos primeiros 72 bytes e sufixos diferentes são rejeitadas, e nenhuma delas é truncada, derivada ou verificada.
- [x] Os testes cobrem o limite com caracteres de um byte e com caracteres UTF-8 de múltiplos bytes.
- [x] A resposta de erro indica a regra não atendida e não contém a senha enviada.
- [x] Nenhuma resposta, log ou evento de auditoria contém a senha em texto claro.

## Pendências

Nenhuma.

Resolvida em 2026-10-22:

- **Critério dos 73 bytes:** o critério citava login, cadastro, alteração e redefinição. Por decisão de Eduardo Kipper em 2026-10-22, registrada na [revisão do docs-sura#145](https://github.com/SURA-Team/docs-sura/pull/145), o cadastro sai do critério, porque não recebe senha (docs-sura#39). A alteração, que a TASK-AUTH-039 levou para o `auth-api` com a `changePassword`, continua no critério e é coberta pelo SURA#40. A decisão substitui a de 07/10, registrada na [revisão do SURA#40](https://github.com/SURA-Team/SURA/pull/40), que limitava o critério a login e redefinição.

---

**Área:** Backend · **Módulo:** Autenticação e Acessos · **Task vigente:** [TASK-AUTH-017](../../09-tasks/backend/task-auth-017-bcrypt-custo-12-e-politica-de-senha.md)
