---
tipo: task
status: aprovado
identificador: TASK-UX-015
execucao: concluida
modulo:
  - estrutura-organizacional
  - usuarios
area: ux-ui
atualizado_em: 2026-10-16
aprovado_por: Bianca Volpato
aprovado_em: 2026-10-16
tags:
  - tipo/task
  - status/aprovado
  - area/ux-ui
  - modulo/estrutura-organizacional
  - modulo/usuarios
  - execucao/concluida
---

# TASK-UX-015 — Criar as telas de Vínculos em alta fidelidade

## Objetivo

Desenhar no Figma, em alta fidelidade e com os componentes do Design System, as telas do menu **Vínculos** e os ajustes nos cadastros de setor e de cargo, para que a especificação de UX/UI e a Task de frontend de Vínculos tenham frames definitivos como referência.

## Contexto

Categoria: UX/UI. Módulos: Estrutura Organizacional e Usuários.

Em 2026-10-09, Eduardo Kipper definiu com Produto e UX/UI o menu Vínculos, a partir de esboços de baixa fidelidade, e os cadastros de setor e de cargo deixaram de manter vínculos. As decisões estão na [TASK-DOC-043 — Documentar o menu de Vínculos e tirar os vínculos dos cadastros](../documentacao/task-doc-043-documentar-o-menu-de-vinculos.md). As regras de perfis, a árvore de cargos e as travas estão no [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](../../02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md), na versão revista no PR #55.

Fluxo dos esboços:

| Tipo de vínculo | Tela de lista | Tela de seleção |
| --- | --- | --- |
| Propriedades | Tipo de propriedade: Sede ou Hotéis | Setores do tipo, com "adicionar setor" |
| Setores | Setores, com filtro e "adicionar setor" | Cargos do setor, com "adicionar cargo" |
| Cargos | Cargos, com filtro e "adicionar cargo" | Perfis do cargo e cargo superior, com "adicionar perfil" |
| Perfis | Perfis, com filtro e "adicionar perfil" | Permissões do perfil |

O botão "adicionar" leva às telas de cadastro de setor, de cargo e de perfil que já existem.

## Repositório e branch

- **Arquivo de design:** Figma, arquivo e página das telas em alta fidelidade PENDENTES
- **Repositório da documentação:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `docs/task-ux-015-telas-de-vinculos-alta-fidelidade`
- **Branch base:** `main`
- **Responsável:** PENDENTE

## O que deve ser feito (escopo)

- Desenhar a entrada do menu Vínculos e a seleção do tipo de vínculo, mostrando só os tipos que a pessoa pode ver ou editar;
- desenhar as telas de lista e de seleção dos quatro tipos de vínculo da tabela acima;
- desenhar, em Vínculos → Cargos, a escolha do cargo superior da árvore de cargos;
- desenhar os ajustes nos cadastros: setor sem a etapa de cargos e cargo sem setor, com a escolha de ao menos um perfil;
- desenhar o aviso, no cadastro do cargo, de quando os perfis não forem gravados e o cargo precisar ser concluído em Vínculos → Cargos;
- desenhar o aviso fixo exibido aos administradores enquanto o SURA tiver um único administrador;
- desenhar, por tela, os estados aplicáveis: carregando, vazio, nenhum resultado, erro, sem permissão, alterações salvas, descartar alterações e, nos setores do tipo e nos cargos do setor, conflito de edição;
- desenhar os bloqueios: retirada de setor com usuários ou convites pendentes nas propriedades do tipo, retirada de cargo com ocupantes ou convites pendentes no setor, e cargo superior que forma ciclo ou está inativo;
- desenhar o aviso de alcance da troca dos setores de um tipo, que vale para todas as propriedades do tipo;
- registrar os frames no [Inventário de wireframes](../../05-experiencia-do-usuario/figma/inventario-de-wireframes.md) e nas [Referências do Figma](../../05-experiencia-do-usuario/figma/referencias-do-figma.md).

## O que não deve ser feito (fora do escopo)

- Especificação de UX/UI e textos das mensagens das telas de Vínculos, que ficam na Task de UX/UI de especificação criada pela TASK-DOC-043;
- telas de perfis da pessoa e de transferência de usuário, que pertencem às telas de Usuários;
- decidir regras de negócio, permissões ou contratos;
- criar componentes novos sem registrar no [Design System do SURA](../../05-experiencia-do-usuario/design-system/design-system-do-sura.md).

## Regras e referências

- [TASK-DOC-043 — Documentar o menu de Vínculos e tirar os vínculos dos cadastros](../documentacao/task-doc-043-documentar-o-menu-de-vinculos.md), seção Contexto;
- [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](../../02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md);
- [ADR-017 — Presença multivalorada e vínculo atômico de setores](../../02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md), quanto ao aviso de alcance e ao conflito de edição;
- [Especificação de UX/UI — Estrutura Organizacional](../../05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md), para os estados comuns e os cadastros existentes;
- [Design System do SURA](../../05-experiencia-do-usuario/design-system/design-system-do-sura.md) e [Referências do Figma](../../05-experiencia-do-usuario/figma/referencias-do-figma.md).

## Dependências

- Aprovação da TASK-DOC-043 e merge do PR #55, que trazem as decisões das telas;
- esboços de baixa fidelidade do menu Vínculos, apresentados por Eduardo Kipper em 2026-10-09.

## Entregáveis

- Frames em alta fidelidade no Figma, com os componentes do Design System;
- Inventário de wireframes e Referências do Figma atualizados com os links e os `node-id` dos frames.

Desbloqueia: a Task de UX/UI de especificação e a Task de frontend das telas de Vínculos, criadas pela TASK-DOC-043.

## Critérios de aceite

- [x] Existe um frame em alta fidelidade para a entrada do menu Vínculos e para a lista e a seleção de cada um dos quatro tipos de vínculo.
- [x] Vínculos → Cargos tem a escolha do cargo superior.
- [x] O cadastro de setor não tem etapa de cargos, e o cadastro de cargo não tem setor e exige ao menos um perfil.
- [x] Cada tela tem frames dos estados de carregando, vazio, nenhum resultado, erro e sem permissão.
- [x] Os setores do tipo e os cargos do setor têm frames de conflito de edição e de retirada bloqueada.
- [x] A troca dos setores de um tipo tem frame do aviso de alcance.
- [x] O aviso de administrador único tem frame.
- [x] Os frames usam instâncias de componentes do Design System, sem elementos soltos no lugar de componentes existentes.
- [x] O Inventário de wireframes lista cada frame novo com link e `node-id`.

## Pendências

> **PENDENTE:** definir o responsável pela Task.

> **PENDENTE:** definir em qual arquivo e em qual página do Figma ficam as telas em alta fidelidade. Os frames atuais estão no arquivo WIREFRAME, e a antiga página de alta fidelidade (`24:68`) foi substituída na reorganização de 2026-10-03.
