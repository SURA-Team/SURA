---
tipo: ux
status: aprovado
modulo:
  - estrutura-organizacional
  - usuarios
area: ux-ui
atualizado_em: 2026-12-13
tags:
  - status/aprovado
  - tipo/ux
  - modulo/estrutura-organizacional
  - modulo/usuarios
  - area/ux-ui
---

# Fluxo do Usuário — Vínculos

**S.U.R.A. — Estrutura Organizacional e Usuários**

## 1. Objetivo e escopo

Este documento descreve a navegação do menu **Vínculos**, em que o colaborador mantém os setores de cada tipo de propriedade, os cargos de cada setor, os perfis e o cargo superior de cada cargo e as permissões de cada perfil. O comportamento, as regras e os critérios de aceite estão na [FEAT-ORG-008 — Vínculos](../../03-modulos/estrutura-organizacional/features/feat-org-008-vinculos.md). As decisões são do Tech Lead com Produto e UX/UI, de 2026-10-09, registradas na [TASK-DOC-043](../../09-tasks/documentacao/task-doc-043-documentar-o-menu-de-vinculos.md).

### Incluído

- entrada no menu e escolha do tipo de vínculo;
- lista e seleção de Propriedades, Setores, Cargos e Perfis;
- botão "adicionar" e retorno do cadastro;
- bloqueios, conflito de edição e falhas na gravação.

### Fora do escopo

- os cadastros de setor, de cargo e de perfil, descritos na [Especificação de UX/UI — Estrutura Organizacional](../especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md) e na [Especificação de UX/UI — Usuários](../especificacoes/especificacao-de-ux-ui-usuarios.md);
- os perfis de uma pessoa específica, alterados na tela do usuário ([FEAT-USER-011](../../03-modulos/usuarios/features/feat-user-011-vinculo-de-perfil-ao-usuario.md));
- telas, componentes, propriedades visuais e textos das mensagens, que ficam na [TASK-UX-015](../../09-tasks/ux-ui/task-ux-015-criar-as-telas-de-vinculos-em-alta-fidelidade.md) e na [TASK-UX-016](../../09-tasks/ux-ui/task-ux-016-especificar-as-telas-de-vinculos.md).

## 2. Perfis envolvidos

| Perfil | Participação |
| --- | --- |
| Colaborador com permissão de vínculo | Vê os tipos de vínculo permitidos e edita aqueles para os quais tem a permissão de edição, conforme a seção 6 da [Matriz de permissões de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/matriz-de-permissoes.md) (status: em revisão) |
| Serviço de Estrutura Organizacional | Grava os setores do tipo, os cargos do setor e o cargo superior |
| Serviço de Usuários | Grava os perfis do cargo e as permissões do perfil |

## 3. Visão geral

```text
Menu do aplicativo
└── Vínculos (só com ao menos uma permissão de vínculo)
    ├── Propriedades → Sede ou Hotéis → Setores do tipo
    ├── Setores      → lista com filtro → Cargos do setor
    ├── Cargos       → lista com filtro → Perfis do cargo e cargo superior
    └── Perfis       → lista com filtro → Permissões do perfil
```

Só aparecem os tipos de vínculo que o colaborador pode ver ou editar.

## 4. Fluxo principal

1. O colaborador abre **Vínculos** no menu.
2. O aplicativo mostra os tipos de vínculo permitidos.
3. O colaborador escolhe o tipo e vê a tela de lista.
4. O colaborador usa o filtro, quando houver, e abre um item.
5. O aplicativo mostra a tela de seleção com os itens já vinculados marcados.
6. Sem permissão de edição, o colaborador apenas consulta a seleção.
7. Com permissão de edição, o colaborador marca e desmarca itens e escolhe salvar.
8. O sistema grava a lista completa de uma vez.
9. O aplicativo mostra que as alterações foram salvas.

## 5. Fluxos por tipo de vínculo

### 5.1 Propriedades

1. O colaborador escolhe Sede ou Hotéis.
2. O aplicativo mostra os setores do tipo.
3. O colaborador marca e desmarca setores ativos.
4. Antes de salvar, o aplicativo avisa que a lista vale para todas as propriedades do tipo.
5. O colaborador confirma, e os setores do tipo são substituídos ([FEAT-ORG-002](../../03-modulos/estrutura-organizacional/features/feat-org-002-vinculo-de-setores-a-propriedade.md)).

### 5.2 Setores

1. O colaborador filtra a lista e abre um setor.
2. O aplicativo mostra os cargos do setor, escolhidos entre os cargos ativos do catálogo.
3. O colaborador marca e desmarca cargos e salva; sem nenhum cargo marcado, o aplicativo pede confirmação antes de gravar, pela UX/UI (Bee) em 2026-12-09, na [DEC-064](https://suricatotask.lovable.app/decisoes) do Suricato (q2) ([FEAT-ORG-004](../../03-modulos/estrutura-organizacional/features/feat-org-004-vinculo-de-cargos-ao-setor.md)).

### 5.3 Cargos

1. O colaborador filtra a lista e abre um cargo.
2. O aplicativo mostra os perfis do cargo e o cargo superior na árvore de cargos.
3. O colaborador marca e desmarca perfis, mantendo ao menos um; o `admin` não é oferecido.
4. O colaborador escolhe o cargo superior entre os cargos ativos, ou deixa o cargo no topo.
5. O colaborador salva os perfis e o cargo superior separadamente: cada um tem a própria ação de salvar, e uma gravação não depende da outra ([FEAT-ORG-008](../../03-modulos/estrutura-organizacional/features/feat-org-008-vinculos.md)). Os perfis do cargo valem para convites e transferências futuros, e não mudam os perfis de quem já ocupa o cargo ([ADR-030](../../02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md)).

### 5.4 Perfis

1. O colaborador filtra a lista e abre um perfil.
2. O aplicativo mostra as permissões do perfil, agrupadas pelo módulo que as declarou, com o escopo de cada uma.
3. O colaborador marca permissões e escolhe, para cada uma, irrestrita ou um dos escopos que ela aceita.
4. O colaborador salva ([FEAT-USER-010](../../03-modulos/usuarios/features/feat-user-010-vinculo-de-permissoes-ao-perfil.md)). O `admin` é exibido sem edição das permissões.

## 6. Botão "adicionar"

| Tela | Leva a |
| --- | --- |
| Propriedades → setores do tipo | Cadastro de setor, com volta à seleção |
| Setores → lista | Cadastro de setor |
| Setores → cargos do setor | Cadastro de cargo, com volta à seleção |
| Cargos → lista | Cadastro de cargo |
| Cargos → perfis do cargo | Cadastro de perfil |
| Perfis → lista | Cadastro de perfil |

O botão só aparece para quem tem a permissão de cadastro correspondente.

Nos setores do tipo e nos cargos do setor, a seleção já mostra todos os itens ativos, e o "+ Adicionar" abre direto o cadastro. Ao concluir, o colaborador volta à seleção com o item recém-cadastrado marcado e ainda sem gravar; ao cancelar, volta sem nada novo marcado. Decisão da UX/UI (Bee) de 2026-12-09, na [DEC-045](https://suricatotask.lovable.app/decisoes) do Suricato (q1); o comportamento está na [Especificação de UX/UI — Vínculos](../especificacoes/especificacao-de-ux-ui-vinculos.md), seção 5.3.

> **PENDENTE:** nas demais telas da tabela, definir para onde o colaborador volta ao concluir ou cancelar o cadastro aberto pelo botão "adicionar" e, nos perfis do cargo, se o perfil recém-cadastrado volta já marcado.

## 7. Bloqueios e exceções

| Situação | Ponto do fluxo | Resultado |
| --- | --- | --- |
| Sem nenhuma permissão de vínculo | Passo 1 | O item Vínculos não aparece |
| Sem permissão de edição do tipo | Passo 6 | A seleção é só de consulta |
| Retirada de setor com usuários ativos ou convites pendentes em alguma propriedade do tipo | 5.1, passo 5 | Nada é alterado; o aplicativo mostra as propriedades que impediram a retirada |
| Retirada de cargo com ocupantes ativos ou convites pendentes no setor | 5.2, passo 3 | Nada é alterado; o aplicativo mostra os cargos que impediram a retirada |
| Setor inativo | 5.2, passo 2 | O setor não recebe cargos |
| Lista alterada por outra pessoa durante a edição | 5.1 e 5.2 | A edição não é salva; o colaborador recarrega e vê o que mudou |
| Cargo sem nenhum perfil marcado | 5.3, passo 3 | Não é possível salvar |
| Cargo superior que forma ciclo, é o próprio cargo ou está inativo | 5.3, passo 4 | A alteração é recusada |
| Cargo sem perfil por falha na segunda etapa do cadastro | Retorno do cadastro de cargo | O cadastro avisa e oferece concluir em Vínculos → Cargos (ADR-030) |
| Serviço indisponível na gravação | Passo 8 | A gravação que falhou não é aplicada; o colaborador pode tentar de novo. Em Cargos, a falha de uma das duas gravações não desfaz a outra |
| Saída com alterações não salvas | Qualquer seleção | O aplicativo pede confirmação para descartar |

## 8. Regras gerais

- O menu e cada tipo de vínculo dependem das permissões do colaborador.
- Cada gravação é feita por inteiro: ou a seleção completa é aplicada, ou nada muda. Em Cargos, os perfis e o cargo superior são duas gravações independentes.
- Só setores, cargos e cargos superiores ativos podem ser escolhidos.
- Os cadastros de setor e de cargo não mantêm vínculos; tudo o que eles definem em vínculos é editado aqui.

## Referências

- [FEAT-ORG-008 — Vínculos](../../03-modulos/estrutura-organizacional/features/feat-org-008-vinculos.md)
- [ADR-017 — Presença multivalorada e vínculo atômico de setores](../../02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md)
- [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](../../02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md)
- [Mapa do Módulo — Gestão de Cadastros, Acessos e Arquivos](../sitemap/mapa-do-modulo-gestao-de-cadastros-acessos-e-arquivos.md) (status: em revisão)
