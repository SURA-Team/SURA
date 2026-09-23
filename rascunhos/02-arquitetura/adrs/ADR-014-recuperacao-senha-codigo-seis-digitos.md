---
tipo: adr
status: rascunho
identificador: ADR-014
decisao: proposto
modulo: autenticacao-e-acessos
area: arquitetura
atualizado_em: 2026-09-23
aprovado_por:
aprovado_em:
tags:
  - tipo/adr
  - status/rascunho
  - decisao/proposto
  - modulo/autenticacao-e-acessos
  - area/arquitetura
---

# ADR-014 — Recuperação de senha com código de seis dígitos

| Campo | Valor |
|---|---|
| Status | Proposto |
| Data | 2026-09-23 |
| Decisores | Eduardo Kipper |

## Contexto

O backend enviava um link contendo token. O fluxo aprovado para o aplicativo exige um código de seis dígitos por e-mail e uma etapa explícita de validação antes da definição da nova senha, o que dispensa deep link e funciona igual em qualquer plataforma.

A fonte legada citava e-mail e SMS como canais possíveis, sem escolher.

## Decisão

### Fluxo em três etapas

| Etapa | Operação | Efeito |
|---|---|---|
| 1 | `password/forgot` | Envia um código de seis dígitos por e-mail |
| 2 | `password/verify-code` | Valida o código e emite um `resetToken` |
| 3 | `password/reset` | Aceita o `resetToken` e a nova senha |

Os caminhos ficam sob o prefixo do [ADR-012](../../../docs/02-arquitetura/adrs/ADR-012-versionamento-publico-api-v1.md). Estas operações substituem `POST /auth/password/reset/request` e `POST /auth/password/reset/confirm` da fonte legada.

### Credenciais e limites

| Credencial | Validade | Limites |
|---|---|---|
| Código de seis dígitos | 10 minutos | Até 5 tentativas; novo código invalida o anterior |
| `resetToken` | 10 minutos | Uso único |

Reenvio: permitido após 60 segundos, com no máximo cinco pedidos em 15 minutos, conforme `RNF-SEG-10`.

Código e `resetToken` são persistidos **somente por hash**; o valor bruto nunca é gravado, nem em log, nem em evento de auditoria, conforme o [ADR-008](../../../docs/02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md).

São duas credenciais distintas, com hash, validade e situação de uso próprios, vinculadas à mesma solicitação de recuperação. O `resetToken` só existe depois que o código foi validado com sucesso.

### Canal

**Somente e-mail.**

SMS fica **fora do escopo** do SURA. Sua eventual adoção exige novo ADR, que precisará tratar fornecedor, custo por mensagem, cadastro de telefone verificado e a duplicação dos limites de tentativa e de reenvio.

### Respostas

Falhas específicas retornam HTTP 400 sem revelar se a conta existe: solicitar recuperação para um e-mail inexistente produz a mesma resposta que para um existente.

Os erros do código e do `resetToken` são distintos entre si — inválido, expirado e já utilizado —, porque descrevem a credencial apresentada, e não a existência da conta.

O esgotamento das tentativas do código (HTTP 400, `PASSWORD_CODE_ATTEMPTS_EXCEEDED`) é distinto do excesso de requisições à rota (HTTP 429, `AUTH_RATE_LIMIT_EXCEEDED`), conforme o [ADR-009](../../../docs/02-arquitetura/adrs/ADR-009-redis-para-limite-de-requisicoes-e-cache.md).

### Efeito sobre o acesso

A conclusão do fluxo revoga **todas** as sessões e refresh tokens do usuário, em todos os dispositivos, atendendo `RN-AUTH-10` e o [ADR-005](../../../docs/02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md).

A nova senha obedece à política do [ADR-006](../../../docs/02-arquitetura/adrs/ADR-006-protecao-e-armazenamento-de-senhas.md): de 8 a 128 caracteres, com maiúscula, minúscula, número e símbolo.

## Consequências

- O fluxo funciona sem deep link, o que o torna igual em Android, iOS e no futuro cliente desktop;
- separar a prova de posse do e-mail da troca da senha evita reutilizar a mesma credencial curta em duas etapas;
- um código de seis dígitos tem espaço pequeno, e por isso o limite de cinco tentativas e o limite de requisições do ADR-009 não são opcionais: são o que torna o código seguro;
- o envio de e-mail passa a ser dependência crítica do acesso. Sem ele, quem esquece a senha não entra, e não há canal alternativo;
- a política de quatro classes do ADR-006 tende a aumentar a frequência deste fluxo, que passa a ser caminho comum e não excepcional;
- a entidade `PasswordResetRequest` da [seção 4 do HLD do módulo](../../../docs/03-modulos/autenticacao-e-acessos/hld-do-modulo.md#4-dados-em-alto-nível) previa uma única comprovação e precisa passar a representar duas credenciais distintas;
- revogar todas as sessões significa que trocar a senha em um aparelho desconecta os demais, inclusive os que estavam dentro dos 7 dias do refresh token.

## Alternativas consideradas

Sobre o fluxo:

- **Manter o link com token:** rejeitada por divergir do fluxo aprovado e por depender de deep link;
- **Enviar o código novamente na troca da senha:** rejeitada por reutilizar a mesma credencial curta em duas etapas.

Sobre o canal:

- **E-mail e SMS, com o usuário escolhendo:** atenderia quem não tem acesso fácil ao e-mail corporativo, situação comum em operação hoteleira, e foi preterida pelo custo por mensagem, pela dependência de fornecedor e pela duplicação dos limites;
- **Somente SMS:** rejeitada por contrariar o fluxo aprovado e por tornar telefone verificado pré-requisito de todo cadastro;
- **E-mail agora com SMS registrado como evolução futura sem data:** rejeitada por deixar a decisão em aberto. SMS está fora do escopo e depende de novo ADR.

## Critérios de revisão

Reavaliar o canal único se houver evidência de que uma parte relevante dos colaboradores não acessa o e-mail corporativo com a frequência necessária. Reavaliar a validade de 10 minutos se o tempo de entrega do e-mail mostrar-se próximo desse limite.

## Referências

- [Contrato OpenAPI de Autenticação e Acessos](../../../docs/04-contratos/openapi/autenticacao-e-acessos.openapi.yaml), operações `forgotPassword`, `verifyPasswordCode` e `resetPassword`;
- [Regras de negócio de Autenticação e Acessos](../../../docs/03-modulos/autenticacao-e-acessos/regras-de-negocio.md), `RN-AUTH-09`, `RN-AUTH-10` e `RN-AUTH-11`;
- [Requisitos funcionais de Autenticação e Acessos](../../../docs/03-modulos/autenticacao-e-acessos/requisitos-funcionais.md), `RF-AUTH-07` e `RF-AUTH-08`;
- [Requisitos não funcionais de Autenticação e Acessos](../../../docs/02-arquitetura/requisitos-nao-funcionais/autenticacao-e-acessos.md), `RNF-SEG-07`, `RNF-SEG-08`, `RNF-SEG-09` e `RNF-SEG-10`;
- [HLD do módulo de Autenticação e Acessos, seção 4](../../../docs/03-modulos/autenticacao-e-acessos/hld-do-modulo.md#4-dados-em-alto-nível);
- [Overview de Autenticação e Acessos](../../../docs/03-modulos/autenticacao-e-acessos/README.md);
- [ADR-005 — Ciclo de vida dos tokens e sessões](../../../docs/02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md);
- [ADR-006 — Proteção e armazenamento de senhas](../../../docs/02-arquitetura/adrs/ADR-006-protecao-e-armazenamento-de-senhas.md);
- [ADR-008 — Retenção e integridade da auditoria](../../../docs/02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md);
- [ADR-009 — Redis para limite de requisições e cache](../../../docs/02-arquitetura/adrs/ADR-009-redis-para-limite-de-requisicoes-e-cache.md);
- [ADR-012 — Versionamento em /api/v1](../../../docs/02-arquitetura/adrs/ADR-012-versionamento-publico-api-v1.md);
- [ADR-019 — Respostas e erros de autorização](ADR-019-respostas-autorizacao.md).

---

**Área:** [Arquitetura](../../../docs/00-governanca/areas/area-arquitetura.md) · **Módulo:** [Autenticação e Acessos](../../../docs/00-governanca/areas/modulo-autenticacao-e-acessos.md)
