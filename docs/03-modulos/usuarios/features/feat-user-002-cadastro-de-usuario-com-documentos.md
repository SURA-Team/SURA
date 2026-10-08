---
tipo: feature
status: obsoleto
identificador: FEAT-USER-002
modulo: usuarios
area: produto
atualizado_em: 2026-10-06
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-06
tags:
  - tipo/feature
  - status/obsoleto
  - modulo/usuarios
  - area/produto
---

# FEAT-USER-002 — Cadastro de usuário com documentos

> **Obsoleta desde 2026-10-06.** O cadastro completo feito pelo RH foi substituído pelo cadastro por convite, conforme a [TASK-DOC-041](../../../09-tasks/documentacao/task-doc-041-atualizar-acervo-para-cadastro-por-convite.md). O vínculo oficial passa a ser definido na [FEAT-USER-012 — Convite de funcionário](feat-user-012-convite-de-funcionario.md), os dados pessoais na [FEAT-USER-013 — Autocadastro no primeiro acesso](feat-user-013-autocadastro-no-primeiro-acesso.md) e os documentos na [FEAT-USER-014 — Dados do próprio perfil](feat-user-014-dados-do-proprio-perfil.md). Este documento é mantido apenas por histórico.

## Objetivo

Permitir completar o cadastro de um usuário a partir do pré-cadastro, com os dados completos, o vínculo oficial e os documentos da pessoa.

## Atores

- Recursos Humanos e Administrador.
- Serviço de Arquivos, que guarda os documentos.
- Estrutura Organizacional, que fornece propriedades, setores e cargos.

## Pré-condições

- Existe um pré-cadastro, conforme a [FEAT-USER-001 — Pré-cadastro de usuário](feat-user-001-pre-cadastro-de-usuario.md).
- Os documentos foram enviados pela [FEAT-ARQ-001 — Envio de arquivo com detalhes](../../arquivos/features/feat-arq-001-envio-de-arquivo.md).

## Fluxo principal

1. O colaborador abre o pré-cadastro e completa os dados do usuário.
2. O colaborador define o vínculo oficial: uma propriedade, um setor e um cargo.
3. O colaborador anexa os documentos da pessoa.
4. O sistema valida a compatibilidade do vínculo e registra o usuário.
5. O gestor do usuário é derivado da estrutura, e não informado.
6. O cadastro fica registrado no histórico do usuário.

## Fluxos alternativos e exceções

| Situação | Resultado esperado |
| --- | --- |
| Vínculo incompleto | O cadastro não é concluído; propriedade, setor e cargo são obrigatórios |
| Setor não ativo na propriedade ou cargo que não pertence ao setor | O cadastro não é concluído, e o colaborador é informado da incompatibilidade |
| Documento ainda em verificação | Ver pendência |

## Regras relacionadas

As regras abaixo estão nas [Regras de negócio de Estrutura Organizacional](../../estrutura-organizacional/regras-de-negocio.md) (status: em revisão).

| Regra | Aplicação nesta feature |
| --- | --- |
| ` | Um único vínculo oficial, completo e compatível |
| ` | Gestor derivado da estrutura; o cargo não define o gestor |
| ` | Compatibilidade e situações válidas para o vínculo |

## Estados e validações

| Elemento | Comportamento |
| --- | --- |
| Vínculo oficial | Propriedade, setor e cargo, todos obrigatórios |
| Gestor | Derivado do responsável principal do setor na propriedade ou, na falta, do responsável principal da propriedade |
| Situação do usuário | O Mapa do Módulo prevê ativo, pendente, inativo e bloqueado (status: em revisão) |
| Documentos | Guardados no Serviço de Arquivos e vinculados ao usuário pelo identificador do arquivo, conforme o [ADR-015](../../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md) |

## Critérios de aceite

- [ ] Um cadastro com vínculo completo e compatível é concluído.
- [ ] Um cadastro sem propriedade, setor ou cargo não é concluído.
- [ ] Um cadastro com cargo que não pertence ao setor não é concluído.
- [ ] O gestor do usuário é exibido conforme a estrutura, sem campo para informá-lo.
- [ ] Os documentos anexados aparecem vinculados ao usuário.
- [ ] O cadastro fica registrado no histórico do usuário.

## Referências

- [ADR-015 — Fotos pelo Serviço de Arquivos](../../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md)
- [ADR-025 — Dados de usuário na autenticação](../../../02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md), quanto à senha, que nunca é guardada no Serviço de Usuários
- [Mapa do Módulo — Gestão de Cadastros, Acessos e Arquivos](../../../05-experiencia-do-usuario/sitemap/mapa-do-modulo-gestao-de-cadastros-acessos-e-arquivos.md), seções 6.5, 9.2 e 11.3 (status: em revisão)
- [Modelo de Dados Conceitual Inicial](../../../02-arquitetura/diagramas/modelo-de-dados-conceitual-inicial.md), seção 6.3 (status: em revisão)

## Pendências

> **PENDENTE:** definir a lista de documentos, os tipos aceitos e o tamanho máximo. Item `INV-001` do [Inventário de anotações da TASK-DOC-027](../../../09-tasks/documentacao/inventario-task-doc-027.md).

> **PENDENTE:** definir os dados completos do cadastro e o critério para o usuário nascer ativo ou pendente.

> **PENDENTE:** a seção 23.4 das Regras de negócio de Estrutura Organizacional manda revisar "Gerenciar Múltiplos Vínculos" e "Vincular Usuário ao Gestor". É o conflito C3 do inventário da TASK-DOC-032.

> **PENDENTE:** definir se o cadastro pode ser concluído com documentos ainda em verificação.
