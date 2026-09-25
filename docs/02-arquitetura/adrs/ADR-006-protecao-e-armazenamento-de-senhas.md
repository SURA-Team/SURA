---
tipo: adr
status: aprovado
identificador: ADR-006
decisao: aceito
modulo: autenticacao-e-acessos
area: arquitetura
atualizado_em: 2026-09-24
aprovado_por: Eduardo Kipper
aprovado_em: 2026-09-24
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
| Data | 2026-09-24 |
| Decisores | Eduardo Kipper |

## Contexto

A fonte legada exige hash seguro e cita `bcrypt`, sem registrar parâmetros, estratégia de evolução ou tratamento de credenciais existentes. O HLD legado do módulo recomenda Argon2id como preferível e `bcrypt` como compatível, e trata o bloqueio de reutilização de senhas apenas como evolução futura.

Sem parâmetros e sem formato de armazenamento definidos, a indicação não podia ser tratada como decisão, e o [ADR-014 — Recuperação de senha com código de seis dígitos](ADR-014-recuperacao-senha-codigo-seis-digitos.md) dependia dela para fechar a política de composição da nova senha.

A versão aprovada em 2026-09-23 permitia até 128 caracteres e aceitava, sem erro, que o `bcrypt` truncasse a entrada após 72 bytes. Com esse comportamento, duas entradas diferentes que compartilham os primeiros 72 bytes produzem a mesma credencial efetiva. Esta revisão elimina a truncagem silenciosa e torna explícito o limite que o algoritmo realmente processa.

## Decisão

### Função de derivação

O SURA usa **`bcrypt` com fator de custo 12** para toda senha de usuário.

O valor armazenado é o formato modular do próprio `bcrypt`, que carrega algoritmo, fator de custo e salt no mesmo campo (`$2b$12$…`). Esse formato é o versionamento: o custo com que cada senha foi gravada é sempre legível a partir do hash.

A senha em texto claro nunca é gravada, registrada em log nem devolvida em resposta de erro, conforme o [ADR-011 — Validação HTTP 400 segura e estrita](ADR-011-validacao-http-400-segura-e-estrita.md).

### Política de composição

| Regra | Valor |
|---|---|
| Tamanho mínimo | 8 caracteres |
| Tamanho máximo | 72 bytes após codificação UTF-8 |
| Classes obrigatórias | Maiúscula, minúscula, número e símbolo |

O limite máximo deixa de ser 128 caracteres. Como um caractere pode ocupar mais de um byte em UTF-8, a quantidade máxima de caracteres aceita varia conforme o conteúdo da senha e nunca ultrapassa 72.

O limite de 72 bytes vale para toda entrada de senha, inclusive login, cadastro, alteração e redefinição. O backend codifica a entrada em UTF-8, mede seu tamanho antes de chamar o `bcrypt` e rejeita qualquer valor que exceda o limite com HTTP 400 e código `VALIDATION_ERROR`, conforme o ADR-011.

Nenhuma camada pode truncar a senha, explícita ou implicitamente. A validação do frontend é preventiva, mas o backend permanece como fonte de verdade.

As quatro classes são exigidas somente na criação, alteração e redefinição. O login não reavalia a composição da credencial existente.

### Evolução e credenciais existentes

- Credenciais já gravadas com `bcrypt` e cuja entrada original possuía até 72 bytes permanecem válidas;
- no login bem-sucedido, o fator de custo do hash armazenado é comparado ao vigente; se for menor, a senha é regravada com o custo atual, de forma transparente ao usuário;
- elevar o fator de custo é ajuste operacional e não exige novo ADR, desde que registrado;
- trocar a função de derivação ou introduzir pré-processamento da senha exige novo ADR, que deverá definir o formato resultante e a estratégia de convivência entre formatos;
- hashes `bcrypt` existentes não revelam se a entrada original possuía mais de 72 bytes e foi truncada. Se o SURA já tiver aceitado essas senhas em ambiente com usuários reais, a implantação da rejeição depende de uma estratégia de recuperação definida antes da mudança.

## Consequências

- Duas senhas que compartilham os primeiros 72 bytes, mas diferem no sufixo, deixam de ser aceitas como credenciais equivalentes, pois ambas são rejeitadas quando excedem o limite;
- o contrato OpenAPI e as interfaces precisam informar o limite de 72 bytes em UTF-8, porque `maxLength` sozinho conta caracteres e não representa esse limite;
- o login passa a validar o tamanho em bytes antes da verificação do hash, sem aplicar novamente as regras de composição;
- o fator 12 aumenta o tempo de verificação em relação a fatores menores, o que é o efeito pretendido e precisa ser considerado no dimensionamento da Auth API e no limite de requisições do [ADR-009 — Redis para limite de requisições e cache](ADR-009-redis-para-limite-de-requisicoes-e-cache.md);
- a exigência das quatro classes tende a aumentar o volume do fluxo de recuperação de senha do ADR-014, que passa a ser caminho comum e não excepcional;
- a mensagem de erro de senha fraca ou longa precisa indicar a regra não atendida sem devolver o valor recebido, conforme o ADR-011;
- usuários com credenciais legadas derivadas de entradas superiores a 72 bytes podem precisar redefinir a senha, conforme a pendência desta revisão.

## Alternativas consideradas

- **Manter a truncagem silenciosa do `bcrypt`:** rejeitada porque faz entradas diferentes compartilharem a mesma credencial efetiva e leva o usuário a confiar em um sufixo que não participa da autenticação;
- **Pré-processar a senha antes do `bcrypt`:** rejeitada nesta revisão por introduzir um novo formato de credencial e exigir estratégia específica de versionamento e migração;
- **Argon2id:** indicado como preferível pelo HLD legado do módulo e mais resistente a ataque com GPU, preterido por exigir ajuste de três parâmetros interdependentes — memória, iterações e paralelismo — e por suporte operacional menos maduro na stack Python já adotada;
- **Argon2id para senhas novas, com leitura de `bcrypt` para as existentes:** descartado junto com a alternativa anterior, por manter dois formatos em convivência sem necessidade;
- **`bcrypt` agora com migração futura para Argon2id:** rejeitado por adiar a decisão real e reabrir o assunto mais adiante;
- **Política sem classes obrigatórias, com lista de bloqueio de senhas comuns:** orientação atual do NIST e alternativa avaliada, preterida em favor do formato de classes, mais familiar ao usuário corporativo.

## Critérios de revisão

Reavaliar o fator de custo quando houver dado de carga da Auth API, e reavaliar a função de derivação se o custo 12 deixar de oferecer margem adequada ao hardware disponível ou se o limite de 72 bytes impedir os casos de uso esperados para senhas e frases-senha.

## Referências

- [HLD do módulo de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/hld-do-modulo.md);
- [Regras de negócio de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/regras-de-negocio.md);
- [Requisitos não funcionais de Autenticação e Acessos](../../02-arquitetura/requisitos-nao-funcionais/autenticacao-e-acessos.md);
- [Contrato OpenAPI de Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml);
- [ADR-011 — Validação HTTP 400 segura e estrita](ADR-011-validacao-http-400-segura-e-estrita.md);
- [ADR-014 — Recuperação de senha com código de seis dígitos](ADR-014-recuperacao-senha-codigo-seis-digitos.md);
- [TASK-AUTH-017 — Aplicar bcrypt com custo 12 e a política de composição de senha](../../09-tasks/backend/task-auth-017-bcrypt-custo-12-e-politica-de-senha.md).

---

**Área:** [Arquitetura](../../00-governanca/areas/area-arquitetura.md) · **Módulo:** [Autenticação e Acessos](../../00-governanca/areas/modulo-autenticacao-e-acessos.md)
