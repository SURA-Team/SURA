---
tipo: task
status: obsoleto
identificador: TASK-USER-029
modulo: usuarios
area: frontend
atualizado_em: 2026-12-13
tags:
  - tipo/task
  - status/obsoleto
  - area/frontend
  - modulo/usuarios
---

# TASK-USER-029 — Atualizar o autocadastro no primeiro acesso conforme a revisão de telas

Substituída pela [SPEC-017 — Autocadastro no primeiro acesso](../../../specs/017-autocadastro/spec.md) (ADR-039).

## Objetivo

Atualizar no aplicativo o autocadastro do primeiro acesso, em quatro etapas, com a consulta de CEP, a foto de perfil e todos os estados, para ficar igual aos frames revisados na página REVIEW TELAS do Figma.

## Contexto

Categoria: frontend. Módulo: Usuários.

A [TASK-USER-022](../../../docs/09-tasks/frontend/task-user-022-autocadastro-na-api-real.md) ligou o autocadastro ([FEAT-USER-013](../../../docs/03-modulos/usuarios/features/feat-user-013-autocadastro-no-primeiro-acesso.md)) à API real no aplicativo. Depois disso, as telas foram revisadas no Figma, na página **REVIEW TELAS**, [seção USUÁRIOS → Mobile](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-18290). Esta Task leva ao aplicativo a revisão destas telas:

- [USR 03.1 · Cadastrar — Dados pessoais](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-19013)
- [USR 03.2 · Cadastrar — Endereço — CEP encontrado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-19071)
- [USR 03.3 · Cadastrar — Endereço — CEP não encontrado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-19317)
- [USR 03.4 · Cadastrar — Endereço — CEP inválido](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-19379)
- [USR 03.5 · Cadastrar — Perfil — Foto de perfil](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-19535)
- [USR 03.6 · Cadastrar — Perfil — Foto escolhida](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-19595)
- [USR 03.7 · Cadastrar — Perfil — Erro na foto](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-19654)
- [USR 03.8 · Cadastrar — Revisão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-19441)
- [USR 03.9 · Cadastrar — Perfil — Foto em verificação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-19778)
- [USR 03.10 · Cadastrar — Perfil — Foto recusada](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-21918)
- [USR 03.11 · Cadastrar — Falha ao criar conta](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-19842)
- [USR 03.12 · Cadastrar — Endereço — Consulta do CEP em andamento](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-21022)
- [USR 03.13 · Cadastrar — Dados pessoais — Mensagens de validação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-21084)
- [USR 03.14 · Cadastrar — Dados pessoais — CPF já usado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-21152)
- [USR 03.15 · Cadastrar — Revisão — Enviando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-21216)
- [USR 03.16 · Cadastrar — Foto recusada (notificação)](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-20993)
- [USR 03.17 · Cadastrar — Autocadastro concluído](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-21310)
- [USR 03.18 · Cadastrar — Dados pessoais — Nome e sobrenome vazios](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-22699)

## Repositório e branch

- **Repositório:** `SURA-Team/sura-app`
- **Branch de trabalho:** `feature/task-user-029-atualizar-o-autocadastro-no-primeiro-acesso`
- **Branch base:** `dev`

## O que deve ser feito (escopo)

- "Crie sua conta" em quatro etapas (Dados, Endereço, Perfil e Revisão), com "Etapa X de 4";
- dados pessoais: nome, sobrenome, telefone e CPF, com as mensagens de validação e o CPF já usado (com **Já tenho conta — Entrar**);
- endereço pelo CEP: consulta em andamento, CEP encontrado, não encontrado (preenchimento manual) e inválido;
- foto de perfil opcional: escolher, trocar, remover, pular, erro de tamanho, foto em verificação e foto recusada;
- revisão com os dados pessoais, o endereço e a foto, cada bloco com **Editar**, envio em andamento ("Criando conta…") e falha ao criar a conta, com os dados mantidos;
- autocadastro concluído, com **Ir para o início**;
- pop-up de foto recusada depois da conclusão, com **Enviar nova foto** e **Agora não**.

## O que não deve ser feito (fora do escopo)

- Primeiro acesso e troca da senha temporária, que vêm antes do autocadastro;
- e-mail do convite, já tratado pelas [TASK-AUTH-041](../../../docs/09-tasks/backend/task-auth-041-enviar-e-mail-unico-do-convite.md) e [TASK-AUTH-043](../../../docs/09-tasks/backend/task-auth-043-e-mails-no-visual-do-figma.md);
- mudanças no contrato ou no backend.

## Regras e referências

- Frames revisados na página REVIEW TELAS do Figma, listados no contexto;
- [FEAT-USER-004](../../../docs/03-modulos/usuarios/features/feat-user-004-consulta-e-edicao-de-usuarios.md), [FEAT-USER-006](../../../docs/03-modulos/usuarios/features/feat-user-006-inativacao-de-usuario.md), [FEAT-USER-008](../../../docs/03-modulos/usuarios/features/feat-user-008-busca-de-usuarios-e-perfis.md), [FEAT-USER-012](../../../docs/03-modulos/usuarios/features/feat-user-012-convite-de-funcionario.md) e [FEAT-USER-013](../../../docs/03-modulos/usuarios/features/feat-user-013-autocadastro-no-primeiro-acesso.md);
- [Especificação de UX/UI — Usuários](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-usuarios.md);
- [Contrato OpenAPI de Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml);
- [Regras de negócio](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md), seção `RN-USER`;
- [ADR-016](../../../docs/02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md) e [ADR-026](../../../docs/02-arquitetura/adrs/ADR-026-convite-e-credencial-temporaria.md).

## Requisitos técnicos

- Reaproveitar os serviços, o mock de cliente e os componentes já criados na [TASK-USER-022](../../../docs/09-tasks/frontend/task-user-022-autocadastro-na-api-real.md);
- a ação só aparece como concluída depois da resposta de sucesso; em falha, o aplicativo informa que ela não foi concluída e permite repetir;
- a mensagem de falta de permissão não mostra o nome técnico da permissão;
- textos, cores, espaçamentos e componentes conforme os frames;
- barra de ação fixa no rodapé enquanto a tela rola, onde o frame a mostra.

## Dependências

Nenhuma Task bloqueante identificada.

## Critérios de aceite

- [ ] O autocadastro segue as etapas dos frames USR 03.1, 03.2, 03.5 e 03.8.
- [ ] Nome, sobrenome, telefone ou CPF inválidos ou vazios mostram os erros dos frames USR 03.13 e 03.18, e um CPF já usado mostra o frame USR 03.14.
- [ ] O CEP preenche o endereço como no frame USR 03.2; um CEP não encontrado libera o preenchimento manual (USR 03.3), e um CEP inválido mostra o erro do frame USR 03.4.
- [ ] A foto é opcional; uma foto acima do tamanho mostra o frame USR 03.7, e uma foto recusada não impede a conclusão (USR 03.10 e 03.16).
- [ ] Uma falha ao criar a conta mostra o frame USR 03.11 e mantém os dados; com sucesso, a tela mostra o frame USR 03.17.

## Pendências

> **PENDENTE:** **Formatos da foto.** Os frames aceitam "JPG ou PNG de até 10 MB", mas o [ADR-015](../../../docs/02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md) aceita JPEG, PNG, WebP e HEIC para fotos, com o HEIC convertido para JPEG. Falta confirmar quais formatos a tela oferece.

> **PENDENTE:** **Validação do telefone.** O frame USR 03.13 pede "telefone com DDD", mas a [FEAT-USER-013](../../../docs/03-modulos/usuarios/features/feat-user-013-autocadastro-no-primeiro-acesso.md) deixa pendente a validação do telefone (DDD, celular ou fixo e quantidade de dígitos).

> **PENDENTE:** **Aviso do resultado da foto.** O frame USR 03.9 diz que a pessoa será avisada quando a verificação terminar, e o USR 03.16 mostra um pop-up de foto recusada depois da conclusão. Falta definir quando e onde esse aviso aparece, já que não há canal de notificação definido.
