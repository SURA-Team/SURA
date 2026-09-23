---
tipo: adr
status: em-revisao
identificador: ADR-014
decisao: proposto
modulo: autenticacao-e-acessos
area: arquitetura
atualizado_em: 2026-09-22
aprovado_por:
aprovado_em:
tags:
  - tipo/adr
  - status/em-revisao
  - decisao/proposto
  - modulo/autenticacao-e-acessos
  - area/arquitetura
---

# ADR-014 — Recuperação de senha com código de seis dígitos

| Campo | Valor |
|---|---|
| Status | Proposto |
| Data | 2026-09-22 |
| Decisores | Tech Lead, produto, backend e segurança |

## Contexto

O backend atual envia link contendo token. O fluxo aprovado para o aplicativo exige um código de seis dígitos por e-mail e uma etapa explícita de validação antes da definição da nova senha.

## Decisão

`password/forgot` enviará um código de seis dígitos. `password/verify-code` validará o código e emitirá um `resetToken` opaco, temporário e de uso único. `password/reset` aceitará esse token e a nova senha.

- Código: validade de 10 minutos e até cinco tentativas;
- reenvio: após 60 segundos, no máximo cinco pedidos em 15 minutos;
- novo código invalida o anterior;
- `resetToken`: validade de 10 minutos e uso único;
- códigos e tokens são persistidos somente por hash;
- falhas específicas retornam HTTP 400 sem revelar existência da conta.

### Itens ainda não decididos

> **PENDENTE:** aprovar a decisão proposta acima.

Os itens abaixo foram resolvidos pelo [contrato OpenAPI de Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml), que substitui `POST /auth/password/reset/request` e `POST /auth/password/reset/confirm` da fonte legada:

- caminhos completos sob o prefixo do [ADR-012](ADR-012-versionamento-publico-api-v1.md);
- separação entre o esgotamento das tentativas do código (HTTP 400, `PASSWORD_CODE_ATTEMPTS_EXCEEDED`) e o excesso de requisições à rota (HTTP 429, `AUTH_RATE_LIMIT_EXCEEDED`);
- efeito da conclusão sobre a sessão: revogação de todas as sessões e refresh tokens do usuário, atendendo `RN-AUTH-10`;
- limite de tentativas e de reenvios, registrado em `RNF-SEG-10`.

> **PENDENTE:** confirmar o canal único de e-mail. O [Overview de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/README.md) registra que a fonte legada cita e-mail e SMS.

> **PENDENTE:** registrar na [seção 4 do HLD do módulo de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/hld-do-modulo.md#4-dados-em-alto-nível) como o código e o `resetToken` são persistidos. A entidade atual `PasswordResetRequest` prevê uma única comprovação, e este ADR introduz duas credenciais distintas.

> **PENDENTE:** definir a política completa de composição da nova senha, conforme o [ADR-006](ADR-006-protecao-e-armazenamento-de-senhas.md). O contrato fixa apenas o tamanho entre 8 e 128 caracteres.

## Consequências

### Positivas

- Fluxo adequado ao aplicativo sem depender de deep link;
- separa prova de posse do e-mail da troca da senha;
- reduz reutilização de credenciais temporárias.

### Negativas e riscos

- Códigos curtos exigem rate limit e bloqueio rigorosos;
- substitui o fluxo já implementado e requer nova tela e rota;
- envio de e-mail continua sendo dependência crítica.

## Alternativas consideradas

- **Manter link com token:** rejeitada por divergir do fluxo aprovado;
- **Enviar código novamente na troca:** rejeitada por reutilizar a mesma credencial curta em duas etapas.

## Referências

- [Contrato OpenAPI de Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml), operações `forgotPassword`, `verifyPasswordCode` e `resetPassword` (contrato de API do SURA 1.0.0, seções 4.4 a 4.6);
- [Regras de negócio de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/regras-de-negocio.md), `RN-AUTH-09`, `RN-AUTH-10` e `RN-AUTH-11`;
- [Requisitos funcionais de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/requisitos-funcionais.md), `RF-AUTH-07` e `RF-AUTH-08`;
- [Requisitos não funcionais de Autenticação e Acessos](../requisitos-nao-funcionais/autenticacao-e-acessos.md), `RNF-SEG-07`, `RNF-SEG-08` e `RNF-SEG-09`;
- [ADR-006 — Proteção e armazenamento de senhas](ADR-006-protecao-e-armazenamento-de-senhas.md).

---

**Área:** [Arquitetura](../../00-governanca/areas/area-arquitetura.md) · **Módulo:** [Autenticação e Acessos](../../00-governanca/areas/modulo-autenticacao-e-acessos.md)
