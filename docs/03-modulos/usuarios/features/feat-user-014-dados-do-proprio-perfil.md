---
tipo: feature
status: aprovado
identificador: FEAT-USER-014
modulo: usuarios
area: produto
atualizado_em: 2026-10-06
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-06
tags:
  - tipo/feature
  - status/aprovado
  - modulo/usuarios
  - area/produto
---

# FEAT-USER-014 — Dados do próprio perfil

## Objetivo

Permitir que o usuário consulte os próprios dados e mantenha atualizados os que são de sua responsabilidade, como contato, endereço, foto, dados opcionais e documentos, sem depender do RH.

## Atores

- Usuário autenticado, que consulta e edita o próprio perfil.
- Colaborador com a permissão de editar usuários, que corrige os dados travados para o próprio usuário, conforme a [FEAT-USER-004](feat-user-004-consulta-e-edicao-de-usuarios.md).
- Serviço de Arquivos, que guarda a foto e os documentos, conforme o [ADR-015](../../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md).

## Pré-condições

- O usuário está autenticado e na situação ativo, depois do autocadastro da [FEAT-USER-013](feat-user-013-autocadastro-no-primeiro-acesso.md).

## Fluxo principal

1. O usuário abre o próprio perfil.
2. O sistema mostra os dados pessoais, o vínculo oficial, a data de admissão, a foto e os documentos anexados.
3. O usuário edita um ou mais dados editáveis e salva.
4. O sistema valida e grava os dados.
5. A alteração fica registrada no histórico do usuário, com valor anterior e novo.

### Anexo de documentos

1. O usuário anexa um documento ao próprio perfil.
2. O documento é enviado ao Serviço de Arquivos e fica associado ao usuário.
3. O anexo fica registrado no histórico.

O anexo de documentos é opcional e não é condição para o cadastro.

## Fluxos alternativos e exceções

| Situação | Resultado esperado |
| --- | --- |
| Tentativa de editar um dado travado | A edição não é permitida; o dado aparece somente para leitura |
| Dado travado incorreto | O usuário pede a correção a quem tem a permissão de editar usuários, que corrige pela FEAT-USER-004 |
| Novo CEP não encontrado ou ViaCEP indisponível | O usuário preenche o endereço manualmente, conforme o [ADR-027](../../../02-arquitetura/adrs/ADR-027-consulta-de-endereco-por-cep-com-viacep.md) |
| Campo obrigatório esvaziado | A alteração não é gravada, e o campo é indicado |
| Foto ou documento recusado na verificação de conteúdo | O arquivo não é gravado, e o usuário é informado |

## Regras relacionadas

| Regra | Aplicação nesta feature |
| --- | --- |
| ADR-016 | Vínculo oficial e situação não mudam por edição: usam a [FEAT-USER-005](feat-user-005-transferencia-de-usuario.md) e a [FEAT-USER-006](feat-user-006-inativacao-de-usuario.md) |
| ADR-015 | Foto e documentos são guardados pelo Serviço de Arquivos |
| ADR-027 | Endereço preenchido pelo CEP, com preenchimento manual em caso de falha |

## Estados e validações

Decisão de Eduardo Kipper de 2026-10-06, registrada na TASK-DOC-041 (P-02 e P-10). Novos dados podem ser acrescentados com o tempo.

| Dado | O próprio usuário | Quem corrige |
| --- | --- | --- |
| Nome, sobrenome e CPF | Vê, não edita | Quem tem a permissão de editar usuários, com registro no histórico |
| E-mail | Vê, não edita | Quem tem a permissão de editar usuários; o novo e-mail vale no login seguinte, conforme o [ADR-025](../../../02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md) |
| Propriedade, setor e cargo | Vê, não edita | Mudam só pela transferência (FEAT-USER-005) |
| Data de admissão | Vê, não edita | Quem tem a permissão de editar usuários, com registro no histórico |
| Telefone | Edita | O próprio usuário |
| Endereço (CEP, logradouro, número, complemento, bairro, cidade e UF) | Edita | O próprio usuário |
| Foto de perfil | Edita ou remove | O próprio usuário |
| Dados opcionais, como a data de nascimento | Edita | O próprio usuário |
| Documentos | Anexa | O próprio usuário |

As validações dos campos editáveis são as da [FEAT-USER-013](feat-user-013-autocadastro-no-primeiro-acesso.md). CPF e endereço são vistos só pelo próprio usuário e por quem tem uma permissão específica de dados pessoais.

## Critérios de aceite

- [ ] O perfil mostra os dados pessoais, o vínculo oficial, a data de admissão, a foto e os documentos do próprio usuário.
- [ ] O usuário edita telefone, endereço, foto e dados opcionais, e a alteração fica no histórico, com valor anterior e novo.
- [ ] Nome, sobrenome, CPF, e-mail, propriedade, setor, cargo e data de admissão aparecem somente para leitura e não podem ser alterados pelo próprio usuário.
- [ ] Quem tem a permissão de editar usuários corrige nome, sobrenome, CPF, e-mail e data de admissão, com registro no histórico.
- [ ] O usuário anexa um documento ao próprio perfil, sem que isso seja exigido para o cadastro.
- [ ] Esvaziar um campo obrigatório impede a gravação da alteração.

## Referências

- [FEAT-USER-013 — Autocadastro no primeiro acesso](feat-user-013-autocadastro-no-primeiro-acesso.md)
- [FEAT-USER-004 — Consulta e edição de usuários](feat-user-004-consulta-e-edicao-de-usuarios.md)
- [FEAT-ARQ-001 — Envio de arquivo com detalhes](../../arquivos/features/feat-arq-001-envio-de-arquivo.md)
- [ADR-015 — Fotos pelo Serviço de Arquivos](../../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md)
- [ADR-016 — Mutações de colaboradores no Serviço de Usuários](../../../02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md)
- [TASK-DOC-041 — Atualizar o acervo para o cadastro de funcionários por convite](../../../09-tasks/documentacao/task-doc-041-atualizar-acervo-para-cadastro-por-convite.md), decisões P-02 e P-10

## Pendências

> **PENDENTE:** definir a lista de dados opcionais do perfil. A decisão de 2026-10-06 cita apenas a data de nascimento como exemplo.

> **PENDENTE:** definir quem vê os documentos anexados pelo usuário e em qual categoria eles ficam no Serviço de Arquivos. Pendência P-06 da TASK-DOC-041, tratada na subtask 041.4.

> **PENDENTE:** definir a lista de documentos aceitos, os tipos e o tamanho, conforme o item `INV-001` do [Inventário de anotações da TASK-DOC-027](../../../09-tasks/documentacao/inventario-task-doc-027.md).
