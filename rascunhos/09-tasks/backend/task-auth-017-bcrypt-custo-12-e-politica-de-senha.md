---
tipo: task
status: rascunho
identificador: TASK-AUTH-017
modulo: autenticacao-e-acessos
area: backend
atualizado_em: 2026-09-23
aprovado_por:
aprovado_em:
tags:
  - tipo/task
  - status/rascunho
  - area/backend
  - modulo/autenticacao-e-acessos
---

# TASK-AUTH-017 — Aplicar bcrypt com custo 12 e a política de composição de senha

## Objetivo

Fixar `bcrypt` com fator de custo 12 como função de derivação de senha, regravar hashes com custo defasado no login e aplicar a política de composição de quatro classes.

## Contexto

Módulo de Autenticação e Acessos. O [ADR-006](../../../docs/02-arquitetura/adrs/ADR-006-protecao-e-armazenamento-de-senhas.md) escolhe `bcrypt` com custo 12 e define a política de composição, que até então só tinha o intervalo de 8 a 128 caracteres registrado no contrato.

A exigência das quatro classes tende a aumentar o volume do fluxo de recuperação de senha, que passa a ser caminho comum e não excepcional.

## Escopo

- Gravar toda senha nova com `bcrypt` em custo 12;
- comparar, no login bem-sucedido, o custo do hash armazenado com o vigente, e regravar quando for menor;
- validar a composição da senha no cadastro, na alteração e na redefinição;
- retornar erro de validação que identifique a classe ausente sem devolver o valor recebido.

## Fora do escopo

- Bloqueio de reutilização de senhas anteriores, tratado pela fonte legada apenas como evolução futura e não decidido pelo ADR-006;
- lista de bloqueio de senhas comuns, alternativa avaliada e preterida pelo ADR-006;
- validação na interface, tratada na [TASK-AUTH-020](../frontend/task-auth-020-remover-confirmacao-e-politica-de-senha-na-interface.md).

## Regras e referências

- [ADR-006 — Proteção e armazenamento de senhas](../../../docs/02-arquitetura/adrs/ADR-006-protecao-e-armazenamento-de-senhas.md);
- [ADR-011 — Validação HTTP 400 segura e estrita](../../../docs/02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md), quanto a não devolver o valor recebido;
- [ADR-014 — Recuperação de senha com código de seis dígitos](../../../docs/02-arquitetura/adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md), quanto ao ponto em que a política é aplicada;
- [Contrato OpenAPI de Autenticação e Acessos](../../../docs/04-contratos/openapi/autenticacao-e-acessos.openapi.yaml), que já fixa o intervalo de 8 a 128 caracteres.

## Requisitos técnicos

| Regra | Valor |
|---|---|
| Função | `bcrypt` |
| Fator de custo | 12 |
| Tamanho | 8 a 128 caracteres |
| Classes obrigatórias | Maiúscula, minúscula, número e símbolo |

- O hash armazenado é o formato modular do `bcrypt`, que já carrega algoritmo, custo e salt;
- a regravação por custo defasado ocorre somente após a verificação bem-sucedida da senha, e é transparente ao usuário;
- `bcrypt` trunca a senha em 72 bytes: senhas maiores continuam sendo aceitas, sem erro, conforme o ADR-006;
- a validação da composição ocorre antes da derivação.

## Critérios de aceite

- [ ] Uma senha nova é gravada com prefixo `$2b$12$`.
- [ ] Um login bem-sucedido sobre hash com custo menor que 12 regrava a senha em custo 12, e o usuário não percebe diferença.
- [ ] Um login bem-sucedido sobre hash já em custo 12 não regrava a senha.
- [ ] Uma senha com 7 caracteres retorna HTTP 400 com `VALIDATION_ERROR`.
- [ ] Uma senha de 10 caracteres sem símbolo retorna HTTP 400 com `VALIDATION_ERROR`.
- [ ] A resposta de erro indica qual classe faltou e não contém a senha enviada.
- [ ] Nenhuma resposta, log ou evento de auditoria contém a senha em texto claro.

## Pendências

Nenhuma.

---

**Área:** [Backend](../../../docs/00-governanca/areas/area-backend.md) · **Módulo:** [Autenticação e Acessos](../../../docs/00-governanca/areas/modulo-autenticacao-e-acessos.md)
