---
tipo: task
status: aprovado
identificador: TASK-UX-016
execucao: concluida
modulo:
  - estrutura-organizacional
  - usuarios
area: ux-ui
atualizado_em: 2026-10-21
aprovado_por: Bianca Volpato
aprovado_em: 2026-10-21
tags:
  - status/aprovado
  - tipo/task
  - area/ux-ui
  - modulo/estrutura-organizacional
  - modulo/usuarios
  - execucao/concluida
---

# TASK-UX-016 — Especificar as telas de Vínculos

## Objetivo

Especificar o comportamento, os estados, as validações e as mensagens das telas do menu **Vínculos**, a partir dos frames em alta fidelidade da TASK-UX-015, para que a TASK-ORG-018 implemente as telas sem pendência de comportamento.

## Contexto

Categoria: UX/UI. Módulos: Estrutura Organizacional e Usuários.

Em 2026-10-09, Eduardo Kipper definiu com Produto e UX/UI o menu Vínculos, e os cadastros de setor e de cargo deixaram de manter vínculos, conforme a [TASK-DOC-043 — Documentar o menu de Vínculos e tirar os vínculos dos cadastros](../documentacao/task-doc-043-documentar-o-menu-de-vinculos.md). O comportamento está na [FEAT-ORG-008 — Vínculos](../../03-modulos/estrutura-organizacional/features/feat-org-008-vinculos.md) e a navegação no [Fluxo do Usuário — Vínculos](../../05-experiencia-do-usuario/userflows/fluxo-de-vinculos.md). Os frames são desenhados na [TASK-UX-015 — Criar as telas de Vínculos em alta fidelidade](task-ux-015-criar-as-telas-de-vinculos-em-alta-fidelidade.md).

A [Especificação de UX/UI — Estrutura Organizacional](../../05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md) já especifica a alteração dos setores do tipo de propriedade, na seção 5.6, e as mensagens dela estão na seção 4.5 do [Conteúdo e Mensagens — Estrutura Organizacional](../../05-experiencia-do-usuario/conteudo-e-mensagens/mensagens-de-estrutura-organizacional.md). Essa parte é reaproveitada em Vínculos → Propriedades.

## Repositório e branch

- **Repositório:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `docs/task-ux-016-especificar-telas-de-vinculos`
- **Branch base:** `main`
- **Responsável:** Bianca Volpato

## O que deve ser feito (escopo)

- Especificar a entrada do menu Vínculos e a escolha do tipo de vínculo, com a regra de exibição por permissão da seção 6 da [Matriz de permissões de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/matriz-de-permissoes.md);
- especificar as telas de lista e de seleção de Propriedades, Setores, Cargos e Perfis, com os filtros das listas, a consulta sem permissão de edição e o botão "adicionar";
- especificar, em Vínculos → Cargos, a escolha de ao menos um perfil, sem o `admin`, e a escolha do cargo superior, com as recusas por ciclo, pelo próprio cargo e por cargo inativo, cada uma com a própria ação de salvar, conforme a FEAT-ORG-008;
- especificar, em Vínculos → Perfis, a escolha das permissões agrupadas por módulo e do escopo de cada uma, só entre os escopos que a permissão aceita, e a exibição sem edição do `admin`;
- especificar o aviso fixo de administrador único do ADR-030, no topo da tela de Vínculos, conforme o frame [VINC 08 · Aviso — Administrador único](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2398-3474), indicado por Bianca Volpato em 2026-10-21 no [docs-sura#92](https://github.com/SURA-Team/docs-sura/pull/92);
- especificar os estados de carregando, vazio, nenhum resultado, erro, sem permissão, alterações salvas e descartar alterações e, nos setores do tipo e nos cargos do setor, o conflito de edição;
- especificar os bloqueios: retirada de setor com usuários ou convites pendentes nas propriedades do tipo, retirada de cargo com ocupantes ou convites pendentes no setor, e falha do serviço na gravação;
- redigir as mensagens que ainda não existem: retirada de cargo do setor bloqueada, cargo sem perfil, cargo superior recusado e aviso de perfis do cargo não gravados no cadastro do cargo;
- registrar os frames da TASK-UX-015 usados em cada tela.

## O que não deve ser feito (fora do escopo)

- Desenhar os frames, que ficam na TASK-UX-015;
- especificar os perfis de uma pessoa e a transferência de usuário, que pertencem às telas de Usuários;
- decidir regras de negócio, permissões ou contratos.

## Regras e referências

- [FEAT-ORG-008 — Vínculos](../../03-modulos/estrutura-organizacional/features/feat-org-008-vinculos.md) e [Fluxo do Usuário — Vínculos](../../05-experiencia-do-usuario/userflows/fluxo-de-vinculos.md);
- [ADR-017 — Presença multivalorada e vínculo atômico de setores](../../02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md) e [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](../../02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md);
- [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml) e [Contrato OpenAPI de Usuários](../../04-contratos/openapi/usuarios.openapi.yaml), operações citadas na FEAT-ORG-008;
- [Especificação de UX/UI — Estrutura Organizacional](../../05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md), para os padrões comuns às telas;
- [Design System do SURA](../../05-experiencia-do-usuario/design-system/design-system-do-sura.md).

## Dependências

- Frames da TASK-UX-015;
- aprovação da FEAT-ORG-008 e do Fluxo do Usuário — Vínculos, produzidos pela TASK-DOC-043.

Desbloqueia: [TASK-ORG-018 — Implementar as telas de Vínculos](../frontend/task-org-018-telas-de-vinculos.md).

## Entregáveis

- Especificação de UX/UI das telas de Vínculos, em `docs/05-experiencia-do-usuario/especificacoes/`;
- Conteúdo e Mensagens das telas de Vínculos, em `docs/05-experiencia-do-usuario/conteudo-e-mensagens/`;
- um pull request.

## Critérios de aceite

- [x] A especificação cobre a entrada do menu e a lista e a seleção de cada um dos quatro tipos de vínculo, com o frame de cada tela.
- [x] A especificação diz quais tipos de vínculo e quais ações aparecem para cada permissão da seção 6 da Matriz de permissões.
- [x] Cada tela tem os estados de carregando, vazio, nenhum resultado, erro e sem permissão, e os setores do tipo e os cargos do setor têm o conflito de edição.
- [x] Os bloqueios da retirada de setor e de cargo, do cargo sem perfil e do cargo superior recusado têm comportamento e mensagem.
- [x] O aviso de perfis do cargo não gravados tem texto.
- [x] Nenhuma mensagem repete o valor digitado nem mostra o nome técnico de uma permissão.
- [x] As pendências da FEAT-ORG-008 sobre os filtros e sobre a leitura parcial de Vínculos → Cargos estão resolvidas ou registradas com o documento que as decide.

Evidência: [Especificação de UX/UI — Vínculos](../../05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-vinculos.md) e [Conteúdo e Mensagens — Vínculos](../../05-experiencia-do-usuario/conteudo-e-mensagens/mensagens-de-vinculos.md), entregues no PR #141.

## Pendências

**Responsável (resolvido).** Bianca Volpato, conforme a própria Bianca Volpato em 2026-10-21.

**Documento das telas (resolvido).** As telas de Vínculos ficam numa especificação própria, a Especificação de UX/UI — Vínculos, com o Conteúdo e Mensagens — Vínculos, por decisão de Bianca Volpato de 2026-10-21.

**Aviso de administrador único (resolvido).** O aviso fica no topo da tela de Vínculos, no frame VINC 08, conforme Bianca Volpato em 2026-10-21, no [docs-sura#92](https://github.com/SURA-Team/docs-sura/pull/92).

> **PENDENTE:** ajustar os frames de Vínculos da TASK-UX-015, conforme a verificação de Bianca Volpato de 2026-10-21 no [docs-sura#92](https://github.com/SURA-Team/docs-sura/pull/92). O tipo Perfis (VINC 06.1, 06.2 e 17) e os estados dos perfis do cargo (VINC 07.5, 09.3 e 10.3) já estão desenhados. Faltam:
> - o tipo Perfis em VINC 02 e VINC 02.1, que ainda descrevem Cargos como "Cargo superior de cada cargo";
> - a escolha dos perfis do cargo em VINC 05.2, que só tem o cargo superior;
> - o campo de perfis em VINC 07.3 e VINC 07.4;
> - a retirada do código "CAR-0021" de VINC 07.4, que contraria `RN-ORG-109` e `RN-ORG-110`.
>
> Bianca Volpato faz os ajustes como complemento da TASK-UX-015.
