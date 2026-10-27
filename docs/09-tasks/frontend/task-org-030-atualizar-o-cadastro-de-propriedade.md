---
tipo: task
status: aprovado
identificador: TASK-ORG-030
modulo: estrutura-organizacional
area: frontend
atualizado_em: 2026-10-27
aprovado_por: Bianca Volpato
aprovado_em: 2026-10-27
tags:
  - tipo/task
  - status/aprovado
  - area/frontend
  - modulo/estrutura-organizacional
---

# TASK-ORG-030 — Atualizar o cadastro de propriedade conforme a revisão de telas

## Objetivo

Atualizar no aplicativo o cadastro de propriedade em quatro etapas (dados, endereço, contato e foto), com os estados de formulário, para ficar igual aos frames revisados na página REVIEW TELAS do Figma.

## Contexto

Categoria: frontend. Módulo: Estrutura Organizacional.

A [TASK-ORG-012](../../../docs/09-tasks/frontend/task-org-012-telas-de-propriedades.md) implementou as telas de propriedades no aplicativo. Depois disso, as telas foram revisadas no Figma, na página **REVIEW TELAS**, [seção PROPRIEDADES → Mobile](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-7492). Esta Task leva ao aplicativo a revisão destas telas:

- [PROP 02.1 · Cadastrar — Dados básicos](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-7689)
- [PROP 02.2 · Cadastrar — Endereço](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-7830)
- [PROP 02.3 · Cadastrar — Contato](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-7970)
- [PROP 02.4 · Cadastrar — Foto](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-8281)
- [PROP 02.5 · Cadastrar — Erros de validação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-9111)
- [PROP 02.5 · Cadastrar — Foto — Pré-visualização](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-9377)
- [PROP 02.6 · Cadastrar — Enviando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-9205)
- [PROP 02.6 · Cadastrar — Foto — Erro de envio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-9473)
- [PROP 02.7 · Cadastrar — CNPJ duplicado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-9592)
- [PROP 02.8 · Cadastrar — Concluído](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-9681)
- [PROP 02.9 · Cadastrar — Contato — Campos opcionais](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-10872)
- [PROP 02.10 · Cadastrar — Status — Opções](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-10951)
- [PROP 07.1 · Sem permissão — Cadastrar](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-10191)

## Repositório e branch

- **Repositório:** `SURA-Team/sura-app`
- **Branch de trabalho:** `feature/task-org-030-atualizar-o-cadastro-de-propriedade`
- **Branch base:** `dev`

## O que deve ser feito (escopo)

- Indicador de etapas (Dados, Endereço, Contato, Foto) com "Etapa X de 4 · cerca de 2 min" e etapas concluídas marcadas;
- aviso "Rascunho salvo", guardando o que foi preenchido para retomar o cadastro;
- etapa 1 com CNPJ, nome da propriedade (sugerido a partir do CNPJ, editável) e tipo de propriedade;
- etapas de endereço e contato, com os campos opcionais do contato indicados;
- etapa de foto com área de envio, "Selecionar foto", descrição acessível da foto (até 500 caracteres), orientações da imagem, pré-visualização e erro de envio;
- barra de ação fixa com Cancelar/Voltar e o botão da próxima etapa ("Continuar: Endereço" etc.) ou **Cadastrar propriedade**;
- erros de validação por campo, envio em andamento, CNPJ duplicado e a confirmação de cadastro concluído, com **Vincular setores agora**, **Ver propriedade** e **Cadastrar outra**;
- aviso de sem permissão para cadastrar.

## O que não deve ser feito (fora do escopo)

- Edição da propriedade, tratada na TASK-ORG-032;
- mudanças no contrato ou no backend.

## Regras e referências

- Frames revisados na página REVIEW TELAS do Figma, listados no contexto;
- [Especificação de UX/UI — Estrutura Organizacional](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md);
- [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml);
- [Regras de negócio de Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md).

## Requisitos técnicos

- Reaproveitar os serviços, o mock de cliente e os componentes já criados na [TASK-ORG-012](../../../docs/09-tasks/frontend/task-org-012-telas-de-propriedades.md);
- textos, cores, espaçamentos e componentes conforme os frames;
- barra de ação fixa no rodapé enquanto a tela rola, onde o frame a mostra.

## Dependências

Nenhuma Task bloqueante identificada.

## Critérios de aceite

- [ ] O cadastro segue as quatro etapas dos frames PROP 02.1 a 02.4, com o indicador de etapas e o tempo estimado.
- [ ] Sair e voltar ao cadastro mantém o que foi preenchido, e o aviso "Rascunho salvo" aparece.
- [ ] Um campo obrigatório vazio impede avançar e é indicado como no frame PROP 02.5.
- [ ] O CNPJ de outra propriedade mostra a mensagem de duplicidade do frame PROP 02.7.
- [ ] A foto pode ser pré-visualizada antes do envio, e uma falha no envio aparece como no frame PROP 02.6 (erro de envio).
- [ ] Ao concluir, aparece a confirmação do frame PROP 02.8 com as três ações.
- [ ] Quem não pode cadastrar vê o aviso do frame PROP 07.1.

## Pendências

> **PENDENTE:** **Situação inicial.** O frame PROP 02.1 diz "A propriedade entra como Ativa. Você pode mudar depois", mas o frame PROP 02.10 mostra as opções de situação e a [TASK-ORG-012](../../../docs/09-tasks/frontend/task-org-012-telas-de-propriedades.md) oferece Ativa e Em implantação (`RN-ORG-199`). Falta decidir se a situação sai do cadastro.

> **PENDENTE:** **Nome sugerido pelo CNPJ.** O frame PROP 02.1 preenche o nome da propriedade a partir do CNPJ. Falta confirmar de onde vem esse dado, porque não há operação de consulta de CNPJ no contrato.
