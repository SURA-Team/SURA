---
tipo: task
status: aprovado
identificador: TASK-AUTH-042
execucao: concluida
modulo: autenticacao-e-acessos
area: backend
atualizado_em: 2026-10-23
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-23
tags:
  - tipo/task
  - status/aprovado
  - area/backend
  - modulo/autenticacao-e-acessos
  - execucao/concluida
---

# TASK-AUTH-042 — Gerar a senha temporária do convite curta e fácil de copiar

## Objetivo

Trocar o formato da senha temporária que a Auth API gera no convite por um formato curto e legível, `Kmpt-4829`, para que o convidado consiga copiá-la ou digitá-la do e-mail para o aplicativo sem erro.

## Contexto

Categoria: backend. Módulo: Autenticação e Acessos.

A [TASK-AUTH-037](task-auth-037-emitir-e-revogar-credencial-temporaria.md) gera a senha temporária com 16 caracteres aleatórios, misturando maiúsculas, minúsculas, números e 11 símbolos possíveis, como `Li4NUkXqJQ+&?-YN`. No teste manual de 2026-10-23, a senha chegou no e-mail do convite longa e difícil de copiar.

O [ADR-026 — Convite e credencial temporária](../../02-arquitetura/adrs/ADR-026-convite-e-credencial-temporaria.md) exige só que a senha seja gerada com gerador criptograficamente seguro e atenda à política do [ADR-006 — Proteção e armazenamento de senhas](../../02-arquitetura/adrs/ADR-006-protecao-e-armazenamento-de-senhas.md): no mínimo 8 caracteres, no máximo 72 bytes e as quatro classes, maiúscula, minúscula, número e símbolo. O tamanho de 16 caracteres era escolha da implementação, e não decisão do acervo.

Em 2026-10-23, Eduardo Kipper escolheu o formato de 9 caracteres `Kmpt-4829`, entre as opções de 9 caracteres, 11 caracteres (`Kmpt-4829-Rw`) e manter o atual, e pediu a implementação e o registro desta Task já concluída.

## Repositório e branch

- **Repositório:** [`SURA-Team/SURA`](https://github.com/SURA-Team/SURA)
- **Branch de trabalho:** `backend/task-auth-042-senha-temporaria-legivel`
- **Branch base:** `dev`
- **Responsável:** Eduardo Kipper

## Escopo

- Gerar a senha temporária em dois blocos separados por hífen: uma maiúscula e três minúsculas, depois quatro números;
- manter fora do sorteio os caracteres fáceis de confundir: `0`, `O`, `1`, `l` e `I`;
- usar o hífen como único símbolo.

## Fora do escopo

- O texto e o layout do e-mail do convite, definidos na [TASK-AUTH-041](task-auth-041-enviar-e-mail-unico-do-convite.md);
- a validade, o reenvio, a revogação e a troca obrigatória, que continuam como no ADR-026;
- o limite do bloqueio por tentativas inválidas, PENDENTE na `RN-AUTH-14`.

## Regras e referências

- [ADR-026 — Convite e credencial temporária](../../02-arquitetura/adrs/ADR-026-convite-e-credencial-temporaria.md), seção "Senha temporária";
- [ADR-006 — Proteção e armazenamento de senhas](../../02-arquitetura/adrs/ADR-006-protecao-e-armazenamento-de-senhas.md), seção "Política de composição";
- [Regras de negócio de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/regras-de-negocio.md), `RN-AUTH-14` e `RN-AUTH-39`;
- [TASK-AUTH-037 — Emitir e revogar a credencial temporária do convite](task-auth-037-emitir-e-revogar-credencial-temporaria.md).

## Requisitos técnicos

- A geração continua usando o gerador criptograficamente seguro (`secrets`);
- a senha continua passando pela política do ADR-006, com o hífen como símbolo;
- nenhuma outra parte da emissão muda: só o hash é gravado, e a senha bruta só aparece no e-mail.

## Critérios de aceite

- [x] A senha temporária gerada segue o formato `Kmpt-4829`: uma maiúscula, três minúsculas, hífen e quatro números, com 9 caracteres.
- [x] Nenhuma senha gerada contém `0`, `O`, `1`, `l` ou `I`.
- [x] A senha gerada atende à política do ADR-006: pelo menos 8 caracteres, até 72 bytes e as quatro classes.
- [x] Os testes da emissão, do reenvio, da revogação e do login com a senha temporária continuam passando.

## Pendências

> **PENDENTE:** o formato tem cerca de 30 bits de aleatoriedade, menos que os 16 caracteres anteriores. A proteção contra tentativas depende do bloqueio da `RN-AUTH-14`, cujo limite ainda não foi definido, e da validade de 24 horas do ADR-026.
