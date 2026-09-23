---
tipo: adr
status: aprovado
identificador: ADR-006
decisao: aceito
modulo: autenticacao-e-acessos
area: arquitetura
atualizado_em: 2026-09-23
aprovado_por: Eduardo Kipper
aprovado_em: 2026-09-23
tags:
  - tipo/adr
  - status/aprovado
  - decisao/aceito
  - modulo/autenticacao-e-acessos
  - area/arquitetura
---

# ADR-006 — Proteção e armazenamento de senhas

| Campo | Valor |
|---|---|
| Status | Aceito |
| Data | 2026-09-23 |
| Decisores | Eduardo Kipper |

## Contexto

A fonte legada exige hash seguro e cita `bcrypt`, sem registrar parâmetros, estratégia de evolução ou tratamento de credenciais existentes. O HLD legado do módulo recomenda Argon2id como preferível e `bcrypt` como compatível, e trata o bloqueio de reutilização de senhas apenas como evolução futura.

Sem parâmetros e sem formato de armazenamento definidos, a indicação não podia ser tratada como decisão, e o [ADR-014](ADR-014-recuperacao-senha-codigo-seis-digitos.md) dependia dela para fechar a política de composição da nova senha.

## Decisão

### Função de derivação

O SURA usa **`bcrypt` com fator de custo 12** para toda senha de usuário.

O valor armazenado é o formato modular do próprio `bcrypt`, que carrega algoritmo, fator de custo e salt no mesmo campo (`$2b$12$…`). Esse formato é o versionamento: o custo com que cada senha foi gravada é sempre legível a partir do hash.

A senha em texto claro nunca é gravada, registrada em log nem devolvida em resposta de erro, conforme o [ADR-011](ADR-011-validacao-http-400-segura-e-estrita.md).

### Política de composição

| Regra | Valor |
|---|---|
| Tamanho mínimo | 8 caracteres |
| Tamanho máximo | 128 caracteres |
| Classes obrigatórias | Maiúscula, minúscula, número e símbolo |

O intervalo de 8 a 128 é o já registrado no [contrato OpenAPI de Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml), e não muda. As quatro classes são exigência nova e valem tanto no cadastro quanto na redefinição do ADR-014.

### Evolução e credenciais existentes

- Credenciais já gravadas com `bcrypt` permanecem válidas;
- no login bem-sucedido, o fator de custo do hash armazenado é comparado ao vigente; se for menor, a senha é regravada com o custo atual, de forma transparente ao usuário;
- elevar o fator de custo é ajuste operacional e não exige novo ADR, desde que registrado;
- trocar a função de derivação exige novo ADR, que deverá definir a estratégia de convivência entre os dois formatos.

## Consequências

- O login passa a ter uma etapa condicional de regravação, executada apenas quando o custo estiver defasado;
- o fator 12 aumenta o tempo de verificação em relação a fatores menores, o que é o efeito pretendido e precisa ser considerado no dimensionamento da Auth API e no limite de requisições do [ADR-009](ADR-009-redis-para-limite-de-requisicoes-e-cache.md);
- a exigência das quatro classes tende a aumentar o volume do fluxo de recuperação de senha do ADR-014, que passa a ser caminho comum e não excepcional;
- a mensagem de erro de senha fraca precisa dizer qual classe faltou sem devolver o valor recebido, o que o ADR-011 já exige;
- o formato modular do `bcrypt` limita a senha efetiva a 72 bytes: senhas mais longas que isso são truncadas pela função, e o máximo de 128 caracteres do contrato continua aceito sem erro.

## Alternativas consideradas

- **Argon2id:** indicado como preferível pelo HLD legado do módulo e mais resistente a ataque com GPU, preterido por exigir ajuste de três parâmetros interdependentes — memória, iterações e paralelismo — e por suporte operacional menos maduro na stack Python já adotada;
- **Argon2id para senhas novas, com leitura de `bcrypt` para as existentes:** descartado junto com a alternativa anterior, por manter dois formatos em convivência sem necessidade;
- **`bcrypt` agora com migração futura para Argon2id:** rejeitado por adiar a decisão real e reabrir o assunto mais adiante;
- **Política sem classes obrigatórias, com lista de bloqueio de senhas comuns:** orientação atual do NIST e alternativa avaliada, preterida em favor do formato de classes, mais familiar ao usuário corporativo.

## Critérios de revisão

Reavaliar o fator de custo quando houver dado de carga da Auth API, e reavaliar a função de derivação se o custo 12 deixar de oferecer margem adequada ao hardware disponível.

## Referências

- [HLD do módulo de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/hld-do-modulo.md);
- [Regras de negócio de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/regras-de-negocio.md);
- [Requisitos não funcionais de Autenticação e Acessos](../requisitos-nao-funcionais/autenticacao-e-acessos.md);
- [Contrato OpenAPI de Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml);
- [ADR-011 — Validação HTTP 400 segura e estrita](ADR-011-validacao-http-400-segura-e-estrita.md);
- [ADR-014 — Recuperação de senha com código de seis dígitos](ADR-014-recuperacao-senha-codigo-seis-digitos.md);
- [TASK-AUTH-017 — Aplicar bcrypt com custo 12 e a política de composição de senha](../../09-tasks/backend/task-auth-017-bcrypt-custo-12-e-politica-de-senha.md).

---

**Área:** [Arquitetura](../../00-governanca/areas/area-arquitetura.md) · **Módulo:** [Autenticação e Acessos](../../00-governanca/areas/modulo-autenticacao-e-acessos.md)
