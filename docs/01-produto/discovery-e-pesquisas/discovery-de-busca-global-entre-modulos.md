---
tipo: produto
aliases:
  - Discovery de busca global entre módulos
status: aprovado
modulo:
  - estrutura-organizacional
  - usuarios
  - arquivos
area: produto
atualizado_em: 2026-12-04
tags:
  - tipo/produto
  - status/aprovado
  - area/produto
  - modulo/estrutura-organizacional
  - modulo/usuarios
  - modulo/arquivos
---

# Discovery de busca global entre módulos

## 1. Objetivo

Registrar a oportunidade de uma busca única, que encontre propriedades, setores, cargos, usuários e arquivos a partir de um só campo. O documento reúne as hipóteses, as restrições já decididas e as alternativas em alto nível, para orientar a decisão de Produto e, depois, a decisão de arquitetura.

Este documento é uma proposta. A busca global **não está decidida** e **não faz parte do MVP atual**.

## 2. Situação atual

- No recorte do MVP, feito pelo papel de PO em 2026-10-02 e registrado na seção 5 do inventário da [TASK-DOC-032](../../09-tasks/documentacao/task-doc-032-definir-funcionalidades-de-usuarios-estrutura-e-arquivos.md), a busca é feita **dentro de cada módulo**, e a consulta global entre módulos fica para depois.
- A busca por módulo está descrita nas Feature Specs [FEAT-ORG-007](../../03-modulos/estrutura-organizacional/features/feat-org-007-busca-na-estrutura-organizacional.md) (propriedades, setores e cargos), [FEAT-USER-008](../../03-modulos/usuarios/features/feat-user-008-busca-de-usuarios-e-perfis.md) (usuários e perfis) e [FEAT-ARQ-007](../../03-modulos/arquivos/features/feat-arq-007-busca-de-arquivos.md) (arquivos).
- A área Consultas do [Mapa do Módulo — Gestão de Cadastros, Acessos e Arquivos](../../05-experiencia-do-usuario/sitemap/mapa-do-modulo-gestao-de-cadastros-acessos-e-arquivos.md), seções 6.4 e 11.7 (status: em revisão), prevê consultas por entidade e filtros avançados reunidos numa mesma área do menu. É o único indício da necessidade nas fontes do acervo.
- A [Visão do Produto do SURA](../visao-e-estrategia/visao-do-produto.md) inclui "busca" na capacidade de Gestão de Cadastros, Acessos e Arquivos, sem dizer se ela é por módulo ou global.
- A [Pesquisa de dores operacionais e comunicação](pesquisa-de-dores-operacionais-e-comunicacao.md) não traz evidência sobre dificuldade de encontrar informações entre módulos.

## 3. Oportunidade

Um colaborador pode precisar encontrar algo sem saber em qual módulo está: por exemplo, digitar o nome de uma pessoa e ver o usuário, os arquivos ligados a ela e a propriedade em que trabalha. Com a busca por módulo, ele precisa saber antes em qual tela procurar.

A oportunidade é uma hipótese: nenhuma fonte confirma a frequência nem o impacto desse problema.

## 4. Hipóteses a validar

| # | Hipótese | Como validar |
| --- | --- | --- |
| H1 | Colaboradores procuram informações sem saber em qual módulo elas estão | Entrevista ou observação de uso depois do MVP |
| H2 | A busca por módulo do MVP não basta para esses casos | Uso das buscas por módulo e pedidos de suporte depois do MVP |
| H3 | Um resultado agrupado por tipo, com os primeiros itens de cada um, atende à maior parte dos casos | Teste de usabilidade com protótipo |
| H4 | Os perfis que mais precisariam da busca global são RH e Administrador | Entrevista com quem atua como RH e como Administrador; a [Matriz de permissões de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/matriz-de-permissoes.md) descreve permissões, e não perfis (TASK-DOC-051) |
| H5 | Além de nome, a busca global precisa encontrar por CPF, e-mail ou CNPJ | Entrevista com RH |

## 5. Restrições já decididas

Qualquer solução precisa respeitar:

| Restrição | Fonte |
| --- | --- |
| Cada serviço tem banco próprio; nenhum serviço consulta o banco de outro | [ADR-001 — Persistência por microsserviço](../../02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md) |
| A busca só pode devolver o que o colaborador tem permissão de ver, inclusive nas permissões condicionais por setor, propriedade e cadeia de gestão | [ADR-007 — Modelo de autorização](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md) |
| A mensageria está fora da arquitetura inicial | [Seção 5.4 do HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md#54-comunicação-entre-serviços) |
| Dado replicado exige origem e estratégia de atualização documentadas | [Seção 6.1 do HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md#61-dados-relacionais) |
| As telas não devem conhecer a topologia dos serviços | [ADR-016 — Mutações de colaboradores no Serviço de Usuários](../../02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md), que rejeitou a composição no aplicativo por esse motivo |
| Dados pessoais, como nome, e-mail e CPF, exigem tratamento compatível com a LGPD | [HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md), seção 7 |

## 6. Alternativas em alto nível

As alternativas abaixo servem de insumo para a decisão técnica, que ainda não foi tomada.

| Alternativa | Como funciona | Vantagens | Custos e riscos |
| --- | --- | --- | --- |
| Busca distribuída | Um componente recebe o termo, chama em paralelo a busca de cada módulo e junta os resultados agrupados por tipo | Não cria infraestrutura nem cópia de dados; cada módulo aplica as próprias permissões; reaproveita as buscas do MVP | Latência do serviço mais lento; um serviço indisponível faz seu grupo sumir do resultado; relevância e paginação entre tipos diferentes são limitadas |
| Índice de busca compartilhado | Um motor de busca guarda uma cópia resumida dos dados de todos os módulos | Resultado rápido, relevância real, tolerância a erros de digitação e paginação única | Dado replicado; atualização exige eventos, e a mensageria está fora da arquitetura inicial, ou varredura periódica, com defasagem; reaplicar as permissões condicionais; dados pessoais em mais um lugar; mais um serviço para operar |
| Modelo de leitura próprio | Um serviço mantém tabelas de leitura com os dados combinados dos módulos | Consulta simples num único lugar | Mesmos custos de replicação, atualização e permissão do índice, sem os ganhos de um motor de busca |

Na busca distribuída, ainda seria preciso decidir onde fica o agregador: no gateway de API ou num serviço próprio. O aplicativo está descartado pela restrição do ADR-016.

## 7. Perguntas em aberto

- A busca global é necessária? Para quais perfis e em quais situações?
- Quais entidades entram: só usuários, propriedades, setores, cargos e arquivos, ou também tarefas e conversas de outros módulos?
- Quais campos são pesquisáveis, e quais exigem cuidado adicional pela LGPD, como o CPF?
- O resultado agrupado por tipo basta, ou é preciso uma lista única ordenada por relevância?
- Qual defasagem entre uma alteração e o resultado da busca é aceitável?
- A busca global substitui as buscas por módulo ou convive com elas?

## 8. Próximos passos

1. Depois do MVP, validar as hipóteses H1 a H5 com os perfis que usam os módulos.
2. Se a busca global for priorizada, registrar a decisão de Produto e o recorte no inventário de funcionalidades.
3. Com as respostas da seção 7, registrar a decisão técnica em ADR próprio, já fechado, escolhendo entre as alternativas da seção 6.

## Referências

- [Inventário de funcionalidades — Gestão de Cadastros, Acessos e Arquivos](../visao-e-estrategia/inventario-de-funcionalidades-de-cadastros-acessos-e-arquivos.md), seção 5
- [Mapa do Módulo — Gestão de Cadastros, Acessos e Arquivos](../../05-experiencia-do-usuario/sitemap/mapa-do-modulo-gestao-de-cadastros-acessos-e-arquivos.md) (status: em revisão)
- [Visão do Produto do SURA](../visao-e-estrategia/visao-do-produto.md)
- [Pesquisa de dores operacionais e comunicação](pesquisa-de-dores-operacionais-e-comunicacao.md)
- ADR-001, ADR-007, ADR-016 e [HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md)

## Pendências

> **PENDENTE:** a validação das hipóteses depende do uso das buscas por módulo depois do MVP e de pesquisa com os perfis. Nenhuma evidência existente confirma a necessidade.
