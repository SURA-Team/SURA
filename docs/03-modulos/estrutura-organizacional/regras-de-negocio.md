---
tipo: regra
aliases:
  - Regras de Negócio — Estrutura Organizacional
  - Regras de Estrutura Organizacional
status: aprovado
modulo: estrutura-organizacional
area: produto
atualizado_em: 2026-12-18
tags:
  - tipo/regra
  - status/aprovado
  - modulo/estrutura-organizacional
  - area/produto
---

# Regras de Negócio — Estrutura Organizacional

**SURA — Gestão de Cadastros, Acessos e Arquivos**

> **Fonte original:** [Regras de Negócio Estrutura Organizacional.pdf](https://drive.google.com/file/d/13pzXUrgcubUlGSUfZUycCf5koKDqI_u7/view)
>
> Este arquivo é uma conversão da fonte original para Markdown. O conteúdo funcional e os identificadores foram preservados; cabeçalhos, rodapés e quebras de página do PDF foram removidos.

**Status:** Versão consolidada para apresentação — documento ainda em elaboração

**Data:** 18/08/2026

**Base documental:** Mapa do Módulo + Casos de Uso — Estrutura Organizacional + decisões de negócio validadas

**Pendências:** listadas na Seção 23 — O que ainda falta para concluir a Estrutura Organizacional

*Documento para alinhamento gerencial e continuidade da especificação.*

## 1. Identificação do Documento

- **Projeto:** SURA — Sistema Unificado Rede Andrade
- **Módulo:** Gestão de Cadastros, Acessos e Arquivos
- **Área:** Estrutura Organizacional
- **Documento:** Regras de Negócio — Estrutura Organizacional
- **Base documental:** Mapa do Módulo + Casos de Uso — Estrutura Organizacional + decisões de negócio validadas
- **Status:** Versão consolidada para apresentação — documento ainda em elaboração
- **Data da consolidação:** 18/08/2026
- **Observação:** A numeração das regras permanece provisória e deverá passar por revisão final de sequência e consistência.

## 2. Objetivo

Este documento consolida as regras de negócio já validadas para a área de Estrutura Organizacional do SURA. Ele registra o comportamento esperado para propriedades, setores, cargos, responsabilidades, vínculos organizacionais, transferências, compatibilidade, inconsistências, histórico, auditoria funcional, consultas, relatórios e a parte de hierarquia já confirmada. O objetivo é fornecer uma referência única para Desenvolvimento, QA, Dados, Infraestrutura, Design, Produto e áreas de negócio, descrevendo o que o sistema deve garantir, sem definir tecnologia ou implementação. Este documento está sendo entregue em versão parcial consolidada: as regras registradas como confirmadas já representam decisões de negócio; os pontos ainda não fechados estão listados ao final.

## 3. Escopo

A área de Estrutura Organizacional contempla, nesta versão:

- propriedades;
- setores globais;
- vínculos Setor × Propriedade;
- cargos;
- responsáveis por propriedade;
- responsáveis por Setor × Propriedade;
- vínculo organizacional oficial dos usuários;
- alteração de cargo;
- transferências entre setores e propriedades;
- inativação e reativação de usuários e seus impactos organizacionais;
- determinação do gestor organizacional a partir das responsabilidades principais;
- validação de compatibilidade dos vínculos;
- identificação e regularização de inconsistências organizacionais;
- histórico e auditoria funcional;
- consultas e relatórios;
- consulta histórica da estrutura por data;
- regras de hierarquia já validadas.

Permanecem fora do detalhamento deste documento:

- matriz completa de Perfis e Permissões;
- configuração detalhada de abrangência de acesso;
- controle detalhado de arquivos;
- logs técnicos e auditoria de segurança;
- atuação eventual ou “extra” em propriedades/setores diferentes do vínculo oficial;
- detalhes técnicos de implementação.

## 4. Definições

### 4.1 Propriedade

Uma propriedade representa uma unidade física ou operacional da Rede Andrade. Pode representar hotel, sede administrativa, futuras sedes ou outras unidades operacionais que venham a existir. Não existe hierarquia de importância entre propriedades.

### 4.2 Setor

Um setor é um cadastro global da organização. O setor não pertence diretamente a uma propriedade. Sua disponibilidade em uma unidade é representada por um vínculo Setor × Propriedade.

### 4.3 Cargo

Um cargo representa a função ocupada pelo usuário dentro de um setor. O cargo:

- é cadastrado no catálogo de cargos, sem setor, e pode constar da lista de cargos de vários setores (`RN-ORG-201`);
- não concede permissões;
- não define, por si só, acesso ao sistema;
- não determina, isoladamente, posição hierárquica.

### 4.4 Perfil

O perfil de acesso determina quais ações e visualizações o usuário pode executar no sistema. Cargo e perfil são conceitos independentes.

### 4.5 Responsabilidade Organizacional Local

A responsabilidade organizacional local identifica quem responde diretamente por uma propriedade ou por uma combinação Setor × Propriedade. Uma responsabilidade pode ser marcada como Principal ou Adicional, conforme as regras deste documento. A responsabilidade não concede automaticamente permissões de sistema.

### 4.6 Vínculo Organizacional Oficial do Usuário

O vínculo organizacional oficial do usuário efetivado é composto obrigatoriamente por:

**1 Propriedade + 1 Setor + 1 Cargo**

O usuário possui somente um vínculo organizacional oficial ativo por vez.

### 4.7 Gestor Organizacional

O gestor organizacional do usuário é derivado das responsabilidades principais existentes na combinação Setor × Propriedade e, na ausência de responsável específico do setor, da responsabilidade principal da propriedade. Não se trata de uma relação livremente escolhida usuário a usuário.

### 4.8 Abrangência Organizacional de Acesso

A abrangência organizacional representa o alcance de determinadas ações ou visualizações e será configurada no bloco de Perfis e Permissões. Ela é distinta da responsabilidade local e não transforma o usuário em responsável pelas propriedades abrangidas.

## 5. Regras de Negócio — Propriedades

### RN-ORG-01 — Conceito de propriedade

O sistema deve permitir o cadastro de propriedades que representem hotéis, sedes administrativas e outras unidades físicas ou operacionais da organização.

### RN-ORG-02 — Identificação da propriedade

Toda propriedade deve possuir um código interno único.

O código é gerado pelo SURA no formato `PRO-` seguido de quatro dígitos, como `PRO-0001`. É sequencial entre as propriedades, único, permanente e nunca reutilizado. Acima de 9999, a numeração continua sem alterar os códigos anteriores. O código não aparece em nenhuma tela. Fonte: decisão de Eduardo Kipper de 2026-10-09, registrada na [TASK-DOC-042](../../09-tasks/documentacao/task-doc-042-conciliar-estrutura-organizacional-com-as-decisoes-do-mvp.md).

### RN-ORG-03 — Status da propriedade

A propriedade deve possuir um dos seguintes status:

- Ativa;
- Inativa.

A situação Em implantação foi retirada pela decisão DOC-059 do Tech Lead, de 2026-10-29 (q1 a q3), confirmada em reunião em 2026-11-13, e DEC-013, de 2026-11-16 ([ADR-037 — Propriedade só Ativa e Inativa](../../02-arquitetura/adrs/ADR-037-propriedade-so-ativa-e-inativa.md)).

A situação de suspensão temporária (`RN-ORG-06`) foi retirada por decisão de Eduardo Kipper de 2026-10-09, registrada na [TASK-DOC-042](../../09-tasks/documentacao/task-doc-042-conciliar-estrutura-organizacional-com-as-decisoes-do-mvp.md). A situação na criação segue a `RN-ORG-199`.

### ~~RN-ORG-04 — Propriedade em implantação~~ (descontinuada)

> **Descontinuada** pela decisão DOC-059 do Tech Lead, de 2026-10-29 (q1 a q3), confirmada em reunião em 2026-11-13, e DEC-013, de 2026-11-16 ([ADR-037 — Propriedade só Ativa e Inativa](../../02-arquitetura/adrs/ADR-037-propriedade-so-ativa-e-inativa.md)): a propriedade só tem as situações Ativa e Inativa. O identificador não deve ser reutilizado.

Texto original, mantido por histórico: uma propriedade com status Em implantação pode receber normalmente:

- setores;
- responsáveis;
- funcionários;
- convites;
- cargos por meio dos setores vinculados;
- demais vínculos organizacionais permitidos.

### RN-ORG-05 — Propriedade ativa

Uma propriedade com status Ativa pode operar normalmente e receber todos os vínculos organizacionais permitidos.

### ~~RN-ORG-06 — Propriedade temporariamente suspensa~~ (descontinuada)

> **Descontinuada** por decisão de Eduardo Kipper de 2026-10-09, registrada na [TASK-DOC-042](../../09-tasks/documentacao/task-doc-042-conciliar-estrutura-organizacional-com-as-decisoes-do-mvp.md): a propriedade não tem mais a situação de suspensão temporária, e as situações são as da `RN-ORG-03`. O identificador não deve ser reutilizado.

Texto original, mantido por histórico: uma propriedade com status Temporariamente suspensa pode permanecer com funcionários ativos e continuar recebendo:

- novos convites;
- novos funcionários;
- transferências;
- novos vínculos com setores;
- alterações de cargos;
- alterações de responsáveis;
- demais vínculos organizacionais permitidos.

### ~~RN-ORG-07 — Dados obrigatórios da suspensão~~ (descontinuada)

> **Descontinuada** por decisão de Eduardo Kipper de 2026-10-09, registrada na [TASK-DOC-042](../../09-tasks/documentacao/task-doc-042-conciliar-estrutura-organizacional-com-as-decisoes-do-mvp.md): sem a situação de suspensão temporária, não há dados de suspensão a exigir. O identificador não deve ser reutilizado.

Texto original, mantido por histórico: ao alterar uma propriedade para Temporariamente suspensa, o sistema deve exigir:

- motivo;
- data de início;
- previsão de retorno ou indicação de prazo indeterminado;
- observação.

### RN-ORG-08 — Transições de status da propriedade

O sistema deve permitir, no mínimo, as seguintes transições:

- Ativa → Inativa;
- Inativa → Ativa.

As transições que envolviam a suspensão temporária foram retiradas por decisão de Eduardo Kipper de 2026-10-09, registrada na [TASK-DOC-042](../../09-tasks/documentacao/task-doc-042-conciliar-estrutura-organizacional-com-as-decisoes-do-mvp.md).

A situação só muda pela inativação e pela reativação (`RN-ORG-10`), que têm ações próprias. A edição da propriedade não altera a situação. Fonte: decisão DOC-059 do Tech Lead, de 2026-10-29 (q1 a q3), confirmada em reunião em 2026-11-13, e DEC-013, de 2026-11-16, registradas na [TASK-DOC-059](../../09-tasks/documentacao/task-doc-059-situacao-inicial-e-transicoes-da-propriedade.md) ([ADR-037 — Propriedade só Ativa e Inativa](../../02-arquitetura/adrs/ADR-037-propriedade-so-ativa-e-inativa.md)).

Texto anterior, mantido por histórico: a transição de Em implantação para Ativa era feita na edição da propriedade, pelo campo de situação (decisão de 2026-10-29 registrada pelo docs-sura#225, substituída pela DOC-059 e pela DEC-013).

### ~~RN-ORG-09 — Suspensão sem prazo~~ (descontinuada)

> **Descontinuada** por decisão de Eduardo Kipper de 2026-10-09, registrada na [TASK-DOC-042](../../09-tasks/documentacao/task-doc-042-conciliar-estrutura-organizacional-com-as-decisoes-do-mvp.md): sem a situação de suspensão temporária, não há prazo de suspensão. O identificador não deve ser reutilizado.

Texto original, mantido por histórico: uma propriedade pode permanecer com status Temporariamente suspensa por prazo indeterminado.

### RN-ORG-10 — Reativação da propriedade

Uma propriedade Inativa pode voltar ao status Ativa.

### RN-ORG-11 — Exclusão em produção

Em ambiente de produção, o sistema não deve disponibilizar exclusão definitiva de propriedade. A opção de exclusão:

- não deve existir na interface de produção;
- não deve ser disponibilizada como operação funcional em produção;
- não deve estar disponível nem mesmo para o perfil Administrador.

### RN-ORG-12 — Exclusão em ambientes de teste

A exclusão definitiva de propriedade pode existir exclusivamente em ambientes de desenvolvimento e teste, restrita a administradores técnicos.

### RN-ORG-198 — Campos obrigatórios da propriedade

O cadastro da propriedade deve possuir, obrigatoriamente:

- tipo;
- nome;
- CNPJ;
- endereço: CEP, UF, cidade e logradouro;
- responsável (`RN-ORG-32`).

Telefone, e-mail, observações e foto são opcionais. A situação não é informada no cadastro: a propriedade é criada sempre Ativa (`RN-ORG-199`). O código interno é gerado pelo SURA (`RN-ORG-02`) e não é informado no cadastro. Fonte: decisão de Eduardo Kipper de 2026-10-09, registrada na [TASK-DOC-042](../../09-tasks/documentacao/task-doc-042-conciliar-estrutura-organizacional-com-as-decisoes-do-mvp.md).

O endereço é dividido em partes — CEP, Estado, Cidade, Logradouro, Número, Complemento e Bairro —, preenchidas pela consulta por CEP ou manualmente, pela decisão [DOC-058](https://suricatotask.lovable.app/decisoes) do Suricato, pergunta q1, do Tech Lead, de 2026-11-06, registrada na [TASK-DOC-058 — Definir o endereço da propriedade e a busca por CEP](../../09-tasks/documentacao/task-doc-058-endereco-da-propriedade-e-busca-por-cep.md). Das partes, são obrigatórias CEP, UF, cidade e logradouro, como na lista acima; Número, Complemento e Bairro são opcionais, como o número no autocadastro, por decisão do executor da TASK-DOC-058 de 2026-11-17. O contrato guarda Logradouro, Número, Complemento e Bairro juntos em `addressLine`, composto pelo aplicativo, por decisão do mesmo executor e data.

### RN-ORG-199 — Situação na criação da propriedade

A propriedade é criada sempre Ativa; quem cadastra não escolhe a situação. Fonte: decisão DOC-059 do Tech Lead, de 2026-10-29 (q1 a q3), confirmada em reunião em 2026-11-13, e DEC-013, de 2026-11-16 ([ADR-037 — Propriedade só Ativa e Inativa](../../02-arquitetura/adrs/ADR-037-propriedade-so-ativa-e-inativa.md)).

Texto anterior, mantido por histórico: na criação, quem cadastra escolhia a situação entre Ativa, para a propriedade em funcionamento, e Em implantação, para a propriedade que estava sendo implantada e já tinha funcionários.

A propriedade não é criada Inativa. Inativa é a propriedade que deixou de fazer parte da rede. Fonte: decisão de Eduardo Kipper de 2026-10-09, registrada na [TASK-DOC-042](../../09-tasks/documentacao/task-doc-042-conciliar-estrutura-organizacional-com-as-decisoes-do-mvp.md).

### 5.1 Inativação de propriedade

### RN-ORG-13 — Restrição por usuários ativos

Uma propriedade não deve ser alterada para Inativa enquanto possuir usuários com vínculo organizacional ativo. Antes da inativação, esses usuários devem ser:

- transferidos para outra propriedade; ou
- inativados.

### ~~RN-ORG-14 — Suspensão não exige remoção de usuários~~ (descontinuada)

> **Descontinuada** por decisão de Eduardo Kipper de 2026-10-13, registrada na [TASK-DOC-042](../../09-tasks/documentacao/task-doc-042-conciliar-estrutura-organizacional-com-as-decisoes-do-mvp.md): sem a situação de suspensão temporária (`RN-ORG-06`), a regra perde o objeto. O identificador não deve ser reutilizado.

Texto original, mantido por histórico: a existência de usuários ativos não deve impedir a alteração da propriedade para Temporariamente suspensa.

### RN-ORG-15 — Preservação do histórico dos usuários

A inativação de uma propriedade não deve apagar vínculos históricos de usuários anteriormente associados a ela.

### RN-ORG-16 — Convites pendentes

Uma propriedade não deve ser inativada enquanto possuir convites pendentes vinculados a ela. Antes da inativação, esses convites devem ser cancelados, com preservação do histórico. Para manter o funcionário em outra propriedade, envia-se um novo convite.

Convites cancelados e usuários que já concluíram o primeiro acesso não são tratados por esta regra.

Fonte: decisão de Eduardo Kipper de 2026-10-07, na subtask 041.5 da [TASK-DOC-041](../../09-tasks/documentacao/task-doc-041-atualizar-acervo-para-cadastro-por-convite.md). Convite pendente é o convite nas situações convidado ou convite expirado ([FEAT-USER-012](../usuarios/features/feat-user-012-convite-de-funcionario.md)); o usuário em cadastro pendente já tem vínculo oficial e segue as regras dos usuários com vínculo ativo, e não as dos convites.

### RN-ORG-17 — Setores globais não são alterados

A inativação de uma propriedade não deve alterar o status global dos setores cadastrados no sistema.

### RN-ORG-18 — Demais propriedades não são afetadas

O encerramento dos vínculos entre uma propriedade inativada e seus setores não deve afetar os vínculos desses mesmos setores com outras propriedades.

### RN-ORG-19 — Encerramento automático Setor × Propriedade

Ao inativar uma propriedade, o sistema deve encerrar automaticamente todos os vínculos ativos Setor × Propriedade associados a ela.

### RN-ORG-20 — Histórico Setor × Propriedade

O encerramento automático do vínculo Setor × Propriedade deve preservar, no mínimo:

- setor;
- propriedade;
- data de início;
- data de encerramento;
- origem da alteração.

### RN-ORG-21 — Encerramento das responsabilidades

Ao inativar uma propriedade, o sistema deve encerrar automaticamente as responsabilidades ativas vinculadas exclusivamente àquela propriedade.

### RN-ORG-22 — Outras responsabilidades permanecem

A inativação de uma propriedade não deve alterar responsabilidades que o mesmo usuário possua em outras propriedades ou setores.

### RN-ORG-23 — Histórico das responsabilidades

O encerramento automático da responsabilidade deve preservar, no mínimo:

- usuário responsável;
- escopo da responsabilidade;
- propriedade;
- data de encerramento;
- origem da alteração.

### RN-ORG-24 — Bloqueio de novos vínculos em propriedade inativa

Uma propriedade Inativa não deve aceitar:

- novos convites;
- novas admissões;
- transferências de usuários para ela;
- novos vínculos com setores;
- novos responsáveis;
- novos vínculos organizacionais em geral.

### RN-ORG-25 — Indisponibilidade para seleção

Enquanto permanecer Inativa, a propriedade deve ficar indisponível para seleção em operações que criem novos vínculos organizacionais.

### RN-ORG-26 — Consulta histórica

Uma propriedade Inativa deve permanecer disponível para consultas e históricos autorizados.

### RN-ORG-27 — Reativação não restaura vínculos

A reativação de uma propriedade não deve restaurar automaticamente vínculos organizacionais encerrados durante a inativação.

### RN-ORG-28 — Novos vínculos após reativação

Após a reativação, setores, responsáveis, usuários e demais vínculos devem ser associados novamente de forma explícita.

### RN-ORG-29 — Convites não são reenviados

Convites cancelados por causa da inativação da propriedade não devem ser reenviados automaticamente na reativação dela.

### RN-ORG-30 — Histórico preservado após reativação

O histórico anterior à inativação deve permanecer preservado e consultável após a reativação.

## 6. Regras de Negócio — Responsáveis

### RN-ORG-31 — Responsável obrigatório da propriedade

Toda propriedade com status Ativa deve possuir pelo menos um responsável ativo.

### RN-ORG-32 — Responsável na criação

A criação de uma propriedade deve ocorrer com pelo menos um responsável ativo definido.

### RN-ORG-33 — Múltiplos responsáveis por propriedade

Uma propriedade pode possuir mais de um responsável ativo simultaneamente.

### RN-ORG-34 — Responsável principal da propriedade

Entre os responsáveis ativos de uma propriedade deve existir exatamente um responsável principal.

### RN-ORG-35 — Único responsável torna-se principal

Quando existir somente um responsável ativo na propriedade, esse usuário deve ser considerado automaticamente o responsável principal.

### RN-ORG-36 — Responsáveis adicionais

Os demais responsáveis ativos da propriedade devem ser considerados responsáveis adicionais e não substituem automaticamente o principal.

### RN-ORG-37 — Alteração do principal

O responsável principal pode ser alterado explicitamente, inclusive mantendo o responsável anterior como adicional.

### RN-ORG-38 — Remoção do principal

Quando a responsabilidade principal for encerrada e permanecerem outros responsáveis ativos, o sistema deve exigir a escolha explícita de um novo principal. O sistema não deve promover automaticamente um responsável adicional.

### RN-ORG-39 — Último responsável

O sistema não deve permitir que uma propriedade Ativa fique sem responsável ativo. Se a operação remover o último responsável, outro deve ser definido antes da conclusão, salvo quando a própria propriedade estiver sendo inativada.

### RN-ORG-40 — Propriedade inativa

Uma propriedade Inativa pode permanecer sem responsável. Na inativação, as responsabilidades vinculadas exclusivamente à propriedade devem ser encerradas com preservação histórica.

### RN-ORG-41 — Responsabilidade específica de Setor × Propriedade

Um vínculo Setor × Propriedade pode possuir responsáveis específicos, mas essa atribuição é opcional quando a propriedade possui responsável principal.

### RN-ORG-42 — Múltiplos responsáveis específicos

Um vínculo Setor × Propriedade pode possuir mais de um responsável específico ativo simultaneamente.

O limite é de 5 responsáveis específicos por Setor × Propriedade, pela decisão DOC-068 do Suricato, pergunta q7, do Tech Lead.

### RN-ORG-43 — Principal do setor

Quando existirem responsáveis específicos em um Setor × Propriedade, exatamente um deles deve ser marcado como Principal.

### RN-ORG-44 — Único responsável específico torna-se principal

Quando existir somente um responsável específico ativo naquele Setor × Propriedade, ele deve ser considerado automaticamente o principal do setor naquela propriedade.

### RN-ORG-45 — Responsáveis adicionais do setor

Responsáveis específicos adicionais não devem substituir automaticamente o principal para fins de gestão organizacional ou hierarquia.

### RN-ORG-46 — Ausência de responsável específico

Quando um Setor × Propriedade não possuir responsável específico, o responsável principal da propriedade deve atuar como referência organizacional padrão para os usuários daquele setor.

### RN-ORG-47 — Alteração ou encerramento do principal do setor

Quando a responsabilidade do principal do setor for encerrada e ainda existirem responsáveis específicos ativos, o sistema deve exigir a seleção explícita de um novo principal.

### RN-ORG-48 — Retorno ao responsável da propriedade

O sistema pode encerrar todas as responsabilidades específicas de um Setor × Propriedade. Nesse caso, a referência organizacional volta a ser o responsável principal da propriedade.

### RN-ORG-49 — Escopo da responsabilidade do setor

A responsabilidade por setor deve estar sempre vinculada à combinação Setor × Propriedade. Ser responsável por um setor em uma propriedade não torna o usuário automaticamente responsável pelo mesmo setor em outras propriedades.

### RN-ORG-50 — Usuário responsável por múltiplos setores

Um usuário pode ser responsável simultaneamente por mais de um Setor × Propriedade, desde que cada responsabilidade seja registrada explicitamente e seja válida.

### RN-ORG-51 — Vínculo oficial diferente do escopo de responsabilidade

O usuário responsável não precisa possuir seu vínculo organizacional oficial na mesma propriedade ou no mesmo setor pelo qual responde.

A regra vale para o responsável da propriedade, mas não para o responsável específico de Setor × Propriedade: este precisa ser colaborador do setor naquela propriedade, com vínculo oficial nela, pela decisão DOC-068 do Suricato, pergunta q8, do Tech Lead. A transferência para fora do setor ou da propriedade encerra a responsabilidade específica, como a inativação (`RN-ORG-111`), por decisão do executor da TASK-DOC-068 de 2026-11-17, registrada no [ADR-036 — Permissões dos responsáveis do setor na propriedade](../../02-arquitetura/adrs/ADR-036-permissoes-dos-responsaveis-do-setor-na-propriedade.md).

Para o responsável da propriedade, a transferência para outra propriedade encerra só a responsabilidade pela propriedade de origem, e o usuário passa a responsável adicional do destino; as outras propriedades pelas quais ele responde, como as do gerente regional, não mudam, conforme a decisão 3 do [ADR-040 — Responsáveis da propriedade: lista, migração e efeitos da transferência](../../02-arquitetura/adrs/ADR-040-responsaveis-da-propriedade-lista-e-transferencia.md).

### RN-ORG-52 — Responsabilidade não cria estrutura

A atribuição de responsabilidade não deve criar automaticamente propriedades, setores ou vínculos Setor × Propriedade inexistentes.

### RN-ORG-53 — Responsabilidade não concede permissão

Ser responsável por uma propriedade ou setor não deve, por si só, conceder permissão para executar ações no SURA. As ações dependem dos Perfis e Permissões atribuídos ao usuário.

### RN-ORG-54 — Histórico das responsabilidades

Criação, alteração de principal, inclusão de adicional e encerramento de responsabilidade devem preservar histórico de vigência e autoria da operação.

## 7. Regras de Negócio — Setores

### RN-ORG-55 — Histórico Setor × Propriedade

O encerramento de um vínculo Setor × Propriedade deve preservar o histórico da relação.

### RN-ORG-56 — Usuários ativos impedem encerramento

Um vínculo Setor × Propriedade não deve ser encerrado enquanto existirem usuários ativos vinculados àquela combinação.

### RN-ORG-57 — Tratamento dos usuários antes do encerramento

Antes de encerrar um vínculo Setor × Propriedade, os usuários ativos devem ser:

- transferidos para outro setor da mesma propriedade;
- transferidos para outra propriedade;
- transferidos para outro setor em outra propriedade; ou
- inativados.

### RN-ORG-58 — Convites pendentes impedem encerramento

Um vínculo Setor × Propriedade não deve ser encerrado enquanto existirem convites pendentes associados àquela combinação. Esses convites devem ser cancelados antes da conclusão; para outro vínculo, envia-se um novo convite. Fonte: decisão de Eduardo Kipper de 2026-10-07, na subtask 041.5 da [TASK-DOC-041](../../09-tasks/documentacao/task-doc-041-atualizar-acervo-para-cadastro-por-convite.md). Convite pendente é o convite nas situações convidado ou convite expirado ([FEAT-USER-012](../usuarios/features/feat-user-012-convite-de-funcionario.md)); o usuário em cadastro pendente já tem vínculo oficial e segue as regras dos usuários com vínculo ativo, e não as dos convites.

### RN-ORG-59 — Responsabilidades encerradas automaticamente

Ao encerrar um vínculo Setor × Propriedade, o sistema deve encerrar automaticamente as responsabilidades específicas associadas àquela combinação.

### RN-ORG-60 — Cadastro global do setor permanece

O encerramento do vínculo Setor × Propriedade não deve alterar o cadastro global do setor nem afetar seus vínculos com outras propriedades.

### RN-ORG-61 — Inativação global do setor

Um setor global somente pode ser alterado para Inativo quando não possuir nenhum vínculo Setor × Propriedade ativo.

### RN-ORG-62 — Usuários devem ser tratados antes da inativação

Antes da inativação global do setor, todos os usuários ativos associados por meio de vínculos Setor × Propriedade devem ser transferidos ou inativados.

### RN-ORG-63 — Convites pendentes devem ser cancelados

Antes da inativação global do setor, todos os convites pendentes associados a ele devem ser cancelados. Fonte: decisão de Eduardo Kipper de 2026-10-07, na subtask 041.5 da [TASK-DOC-041](../../09-tasks/documentacao/task-doc-041-atualizar-acervo-para-cadastro-por-convite.md). Convite pendente é o convite nas situações convidado ou convite expirado ([FEAT-USER-012](../usuarios/features/feat-user-012-convite-de-funcionario.md)); o usuário em cadastro pendente já tem vínculo oficial e segue as regras dos usuários com vínculo ativo, e não as dos convites.

### RN-ORG-64 — Responsabilidades devem estar encerradas

Antes da inativação global do setor, todas as responsabilidades ativas relacionadas ao setor devem estar encerradas.

### RN-ORG-65 — Histórico do setor

A inativação global do setor deve preservar todo o histórico de vínculos anteriores com propriedades, usuários, responsáveis e convites.

### RN-ORG-66 — Código interno do setor

Todo setor deve possuir um código interno único e permanente.

O código é gerado pelo SURA no formato `SET-` seguido de quatro dígitos, como `SET-0001`. É sequencial entre os setores, único, permanente e nunca reutilizado. Acima de 9999, a numeração continua sem alterar os códigos anteriores. O código não aparece em nenhuma tela. Fonte: decisão de Eduardo Kipper de 2026-10-09, registrada na [TASK-DOC-042](../../09-tasks/documentacao/task-doc-042-conciliar-estrutura-organizacional-com-as-decisoes-do-mvp.md).

### RN-ORG-67 — Nome único do setor

O sistema não deve permitir o cadastro de dois setores com o mesmo nome.

### RN-ORG-200 — Campos obrigatórios do setor

O cadastro do setor deve possuir, obrigatoriamente:

- nome (`RN-ORG-67`);
- tipo do setor.

O código interno é gerado pelo SURA (`RN-ORG-66`) e não é informado no cadastro. O cadastro do setor não pede cargos: os cargos do setor são escolhidos no menu Vínculos, tratado na [TASK-DOC-043](../../09-tasks/documentacao/task-doc-043-documentar-o-menu-de-vinculos.md). Fonte: decisão de Eduardo Kipper de 2026-10-09, registrada na [TASK-DOC-042](../../09-tasks/documentacao/task-doc-042-conciliar-estrutura-organizacional-com-as-decisoes-do-mvp.md).

### RN-ORG-68 — Renomeação do setor

O nome de um setor pode ser alterado, desde que a alteração seja registrada no histórico.

### RN-ORG-69 — Histórico da renomeação

O histórico de alteração do setor deve preservar, no mínimo:

- nome anterior;
- nome novo;
- data da alteração;
- usuário responsável.

### RN-ORG-70 — Reativação do setor

Um setor Inativo pode ser reativado posteriormente.

### RN-ORG-71 — Reativação não restaura vínculos

A reativação de um setor não deve restaurar automaticamente vínculos anteriores com propriedades, usuários ou responsáveis.

### RN-ORG-72 — Exclusão em produção

Em ambiente de produção, setores não devem possuir opção de exclusão definitiva.

### RN-ORG-73 — Exclusão em teste

A exclusão definitiva de setores pode existir exclusivamente em ambientes de desenvolvimento e teste, restrita a administradores técnicos.

### RN-ORG-202 — Contagem de propriedades do setor

A contagem de propriedades do setor considera somente as propriedades com status Ativa (`RN-ORG-03`) dos tipos de propriedade aos quais o setor está vinculado. Propriedades com status Inativa não entram na contagem. Fonte: decisão de Eduardo Kipper de 2026-10-21, na revisão do pull request da [TASK-ORG-015](../../09-tasks/backend/task-org-015-integrar-setores-tipos-de-propriedade-e-cargos.md).

## 8. Regras de Negócio — Cargos

### ~~RN-ORG-74 — Cargo pertence a setor~~ (descontinuada)

> **Descontinuada** por decisão de Eduardo Kipper de 2026-10-09, registrada na [TASK-DOC-043](../../09-tasks/documentacao/task-doc-043-documentar-o-menu-de-vinculos.md): o cadastro do cargo não tem setor, e os setores escolhem o cargo no catálogo, conforme a `RN-ORG-201`. O identificador não deve ser reutilizado.

Texto original, mantido por histórico: todo cargo deve estar obrigatoriamente vinculado a um setor.

### ~~RN-ORG-75 — Cargo não pode ser criado sem setor~~ (descontinuada)

> **Descontinuada** junto com a `RN-ORG-74`, por decisão de Eduardo Kipper de 2026-10-09, registrada na [TASK-DOC-043](../../09-tasks/documentacao/task-doc-043-documentar-o-menu-de-vinculos.md). O identificador não deve ser reutilizado.

Texto original, mantido por histórico: o sistema não deve permitir a criação de cargo sem a definição do setor ao qual pertence.

### RN-ORG-76 — Compatibilidade usuário × setor × cargo

Um usuário somente pode ser vinculado a um cargo que conste da lista de cargos do setor de seu vínculo organizacional (`RN-ORG-201`).

Texto anterior, mantido por histórico: um usuário somente pode ser vinculado a um cargo pertencente ao setor de seu vínculo organizacional. Alinhada ao catálogo de cargos na [TASK-DOC-043](../../09-tasks/documentacao/task-doc-043-documentar-o-menu-de-vinculos.md).

### RN-ORG-77 — Disponibilidade do cargo na propriedade

A disponibilidade de um cargo em uma propriedade depende da existência de vínculo ativo entre a propriedade e um setor cuja lista de cargos contenha o cargo (`RN-ORG-201`).

Texto anterior, mantido por histórico: a disponibilidade de um cargo em uma propriedade depende da existência de vínculo ativo entre a propriedade e o setor ao qual o cargo pertence. Alinhada ao catálogo de cargos na [TASK-DOC-043](../../09-tasks/documentacao/task-doc-043-documentar-o-menu-de-vinculos.md).

### RN-ORG-78 — Nome único do cargo

Cada cargo deve possuir nome único em todo o SURA.

### ~~RN-ORG-79 — Cargo pertence a um único setor~~ (descontinuada)

> **Descontinuada** por decisão de Eduardo Kipper de 2026-10-06, registrada na [TASK-DOC-038](../../09-tasks/documentacao/task-doc-038-completar-contrato-de-estrutura-para-as-features.md) e aplicada às regras na [TASK-DOC-042](../../09-tasks/documentacao/task-doc-042-conciliar-estrutura-organizacional-com-as-decisoes-do-mvp.md): o cargo é do catálogo e pode constar da lista de cargos de vários setores, conforme a `RN-ORG-201`. O identificador não deve ser reutilizado.

Texto original, mantido por histórico: cada cargo deve estar vinculado a um único setor.

### RN-ORG-80 — Cargo compatível com o setor

Um usuário somente pode ocupar um cargo que conste da lista de cargos do setor ao qual está vinculado (`RN-ORG-201`).

Texto anterior, mantido por histórico: um usuário somente pode ocupar um cargo pertencente ao setor ao qual está vinculado. Alinhada ao catálogo de cargos na [TASK-DOC-043](../../09-tasks/documentacao/task-doc-043-documentar-o-menu-de-vinculos.md).

### RN-ORG-81 — Duplicidade de nome

O sistema não deve permitir a criação de outro cargo com nome já existente, ainda que seja solicitado para setor diferente.

### RN-ORG-82 — Status do cargo

Todo cargo deve possuir status Ativo ou Inativo.

### RN-ORG-83 — Reativação do cargo

Um cargo Inativo pode ser reativado posteriormente.

### RN-ORG-84 — Ocupantes ativos impedem inativação

Um cargo não deve ser inativado enquanto possuir usuários ativos vinculados a ele.

### RN-ORG-85 — Tratamento dos ocupantes

Antes da inativação do cargo, todos os usuários ativos ocupantes devem ser transferidos para outro cargo compatível ou inativados.

### RN-ORG-86 — Histórico de ocupantes

A inativação do cargo deve preservar o histórico dos usuários que anteriormente o ocuparam.

### RN-ORG-87 — Reativação não restaura ocupantes

A reativação de um cargo não deve restaurar automaticamente vínculos anteriores com usuários.

### RN-ORG-88 — Código interno do cargo

Cada cargo deve possuir um código interno único e permanente.

O código é gerado pelo SURA no formato `CAR-` seguido de quatro dígitos, como `CAR-0001`. É sequencial entre os cargos, único, permanente e nunca reutilizado (`RN-ORG-109` e `RN-ORG-110`). Acima de 9999, a numeração continua sem alterar os códigos anteriores. O código não aparece em nenhuma tela. Fonte: decisão de Eduardo Kipper de 2026-10-09, registrada na [TASK-DOC-042](../../09-tasks/documentacao/task-doc-042-conciliar-estrutura-organizacional-com-as-decisoes-do-mvp.md).

### RN-ORG-89 — Renomeação do cargo

O nome do cargo pode ser alterado.

### RN-ORG-90 — Histórico da renomeação

A alteração do nome do cargo deve registrar, no mínimo:

- nome anterior;
- nome novo;
- data;
- usuário responsável.

### ~~RN-ORG-91 — Cargo não muda diretamente de setor~~ (descontinuada)

> **Descontinuada** por decisão de Eduardo Kipper de 2026-10-06, registrada na [TASK-DOC-038](../../09-tasks/documentacao/task-doc-038-completar-contrato-de-estrutura-para-as-features.md) e aplicada às regras na [TASK-DOC-042](../../09-tasks/documentacao/task-doc-042-conciliar-estrutura-organizacional-com-as-decisoes-do-mvp.md): o cargo não pertence a um setor, e a presença dele em cada setor é definida pela lista de cargos do setor, conforme a `RN-ORG-201`. O identificador não deve ser reutilizado.

Texto original, mantido por histórico: um cargo não deve ser transferido diretamente de um setor para outro.

### RN-ORG-201 — Cargo do catálogo nas listas de cargos dos setores

O cargo é cadastrado no catálogo de cargos e pode constar da lista de cargos de vários setores. A lista de cargos de cada setor é mantida pelo próprio setor, que inclui ou retira cargos ativos do catálogo, conforme o [ADR-020 — Catálogo de cargos em rota própria](../../02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md) e o [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml). Fonte: decisão de Eduardo Kipper de 2026-10-06, registrada na [TASK-DOC-038](../../09-tasks/documentacao/task-doc-038-completar-contrato-de-estrutura-para-as-features.md).

A lista de cargos do setor é mantida em Vínculos → Setores, e não no cadastro do setor (`RN-ORG-200`), conforme a [FEAT-ORG-008 — Vínculos](features/feat-org-008-vinculos.md). Fonte: decisão de Eduardo Kipper de 2026-10-09, registrada na [TASK-DOC-043](../../09-tasks/documentacao/task-doc-043-documentar-o-menu-de-vinculos.md). A definição 4.3 e as `RN-ORG-74` a `RN-ORG-77`, `RN-ORG-80`, `RN-ORG-92`, `RN-ORG-105` e `RN-ORG-107` foram alinhadas ao catálogo na mesma Task.

### RN-ORG-203 — Retirada de cargo da lista do setor

Um cargo não deve ser retirado da lista de cargos de um setor (`RN-ORG-201`) enquanto houver, em qualquer propriedade em que o setor está presente, usuários ativos que ocupam esse cargo nesse setor. A recusa não altera a lista e identifica cada cargo que a impediu, com a quantidade de ocupantes ativos.

Os convites pendentes para esse cargo nesse setor não impedem a retirada: são cancelados automaticamente, e o solicitante é notificado com o motivo. O convidado pode receber novo convite. Convite pendente é o convite nas situações convidado ou convite expirado ([FEAT-USER-012](../usuarios/features/feat-user-012-convite-de-funcionario.md)).

Fonte: decisão de Eduardo Kipper de 2026-10-31, registrada na [TASK-DOC-066](../../09-tasks/documentacao/task-doc-066-bloqueios-de-inativacao-e-de-retirada-de-vinculo.md): a retirada é recusada por ocupantes, com regra própria, e os convites são cancelados com notificação ao solicitante. Opções não escolhidas: a retirada não ser recusada; os convites pendentes também impedirem a retirada, como previa a decisão de Guilherme Fischer de 2026-10-31. As quantidades são informadas por cargo, sem separação por propriedade, por decisão de Guilherme Fischer de 2026-10-31. Opção não escolhida: quantidades por cargo e por propriedade. Motivo: PENDENTE.

> **PENDENTE:** definir quem é o solicitante notificado, quem enviou o convite ou quem executou a operação, e o canal, o texto e o serviço da notificação. Nenhum documento do acervo define essa notificação.

> **PENDENTE:** o [Contrato OpenAPI de Usuários](../../04-contratos/openapi/usuarios.openapi.yaml) não tem a contagem de ocupantes ativos por setor e cargo nem o cancelamento de convites por setor e cargo, necessários para aplicar esta regra. Ficam para Task própria, conforme a TASK-ORG-060.

> **PENDENTE (conflito):** as `RN-ORG-16`, `RN-ORG-58`, `RN-ORG-62`, `RN-ORG-63`, `RN-ORG-64`, `RN-ORG-100` e `RN-ORG-101` ainda tratam convites pendentes, usuários ou responsabilidades como impedimentos, ao contrário das decisões de Eduardo Kipper de 2026-10-31 registradas na [TASK-DOC-066](../../09-tasks/documentacao/task-doc-066-bloqueios-de-inativacao-e-de-retirada-de-vinculo.md). A conciliação fica para a TASK-DOC-052.

### RN-ORG-92 — Novo cargo em transferência de setor

Quando um usuário for transferido para outro setor, deve ser selecionado um cargo ativo que conste da lista de cargos do novo setor (`RN-ORG-201`).

Texto anterior, mantido por histórico: deve ser selecionado um cargo ativo previamente cadastrado no novo setor. Alinhada ao catálogo de cargos na [TASK-DOC-043](../../09-tasks/documentacao/task-doc-043-documentar-o-menu-de-vinculos.md).

### RN-ORG-93 — Histórico da transferência

A transferência de setor e cargo deve preservar o histórico do vínculo anterior.

### ~~RN-ORG-94 — Inativação automática por setor~~ (descontinuada)

> **Descontinuada** por decisão de Eduardo Kipper de 2026-10-14, aplicada às regras na [TASK-DOC-042](../../09-tasks/documentacao/task-doc-042-conciliar-estrutura-organizacional-com-as-decisoes-do-mvp.md): o cargo não pertence a um setor (`RN-ORG-201`), e inativar um cargo do catálogo o tiraria de todos os setores que o listam. A inativação do setor não inativa cargos nem altera a lista de cargos do setor. O identificador não deve ser reutilizado.

Texto original, mantido por histórico: quando um setor global for inativado, os cargos ativos pertencentes a ele devem ser inativados automaticamente, depois de atendidas todas as regras que impedem vínculos ativos ou pendentes.

### ~~RN-ORG-95 — Histórico da inativação automática~~ (descontinuada)

> **Descontinuada** junto com a `RN-ORG-94`, por decisão de Eduardo Kipper de 2026-10-14, aplicada às regras na [TASK-DOC-042](../../09-tasks/documentacao/task-doc-042-conciliar-estrutura-organizacional-com-as-decisoes-do-mvp.md): sem inativação automática de cargos, não há histórico dela a registrar. O histórico da inativação do setor segue a `RN-ORG-65`. O identificador não deve ser reutilizado.

Texto original, mantido por histórico: a inativação automática dos cargos decorrente da inativação do setor deve preservar o histórico dos cargos e de seus antigos ocupantes.

### RN-ORG-96 — Exclusão de cargo em produção

Só pode ser excluído definitivamente o cargo que nunca entrou em uso: o que não consta da lista de cargos de nenhum setor e não tem ocupantes. O cargo em uso não é excluído; para tirá-lo de uso, inativa-se o cargo. Fonte: decisão de Eduardo Kipper de 2026-10-06, registrada na [TASK-DOC-038](../../09-tasks/documentacao/task-doc-038-completar-contrato-de-estrutura-para-as-features.md) e aplicada às regras na [TASK-DOC-042](../../09-tasks/documentacao/task-doc-042-conciliar-estrutura-organizacional-com-as-decisoes-do-mvp.md).

Texto anterior, mantido por histórico: em produção, cargos não devem possuir opção de exclusão definitiva.

### ~~RN-ORG-97 — Exclusão de cargo em teste~~ (descontinuada)

> **Descontinuada** por decisão de Eduardo Kipper de 2026-10-13, registrada na [TASK-DOC-042](../../09-tasks/documentacao/task-doc-042-conciliar-estrutura-organizacional-com-as-decisoes-do-mvp.md): a exclusão de cargo segue a `RN-ORG-96` em todos os ambientes. O identificador não deve ser reutilizado.

Texto original, mantido por histórico: a exclusão definitiva de cargos pode existir exclusivamente em ambientes de desenvolvimento e teste, restrita aos administradores técnicos.

### RN-ORG-98 — Cargo inativo não pode ser usado

Cargos Inativos não devem estar disponíveis para:

- novos convites;
- novos vínculos;
- transferências;
- alterações de cargo.

### RN-ORG-99 — Cargo inativo permanece no histórico

Cargos inativos devem permanecer disponíveis em históricos e consultas autorizadas quando necessários para representar vínculos anteriores.

### RN-ORG-100 — Convites pendentes impedem inativação

O sistema não deve permitir a inativação de um cargo enquanto existirem convites pendentes vinculados a ele, devendo apresentar alerta. Fonte: decisão de Eduardo Kipper de 2026-10-07, na subtask 041.5 da [TASK-DOC-041](../../09-tasks/documentacao/task-doc-041-atualizar-acervo-para-cadastro-por-convite.md). Convite pendente é o convite nas situações convidado ou convite expirado ([FEAT-USER-012](../usuarios/features/feat-user-012-convite-de-funcionario.md)); o usuário em cadastro pendente já tem vínculo oficial e segue as regras dos usuários com vínculo ativo, e não as dos convites.

### RN-ORG-101 — Tratamento dos convites

Antes da inativação do cargo, os convites pendentes vinculados a ele devem ser cancelados. O convite não tem o vínculo alterado: para outro cargo, envia-se um novo convite. Fonte: decisão de Eduardo Kipper de 2026-10-07, na subtask 041.5 da [TASK-DOC-041](../../09-tasks/documentacao/task-doc-041-atualizar-acervo-para-cadastro-por-convite.md). Convite pendente é o convite nas situações convidado ou convite expirado ([FEAT-USER-012](../usuarios/features/feat-user-012-convite-de-funcionario.md)); o usuário em cadastro pendente já tem vínculo oficial e segue as regras dos usuários com vínculo ativo, e não as dos convites.

### RN-ORG-102 — Histórico do convite

O cancelamento ou a expiração do convite não deve apagar seu registro ou suas movimentações.

### RN-ORG-103 — Renomeação com ocupantes ativos

A alteração do nome de um cargo deve ser permitida independentemente da quantidade de usuários ativos vinculados.

### RN-ORG-104 — Renomeação não altera vínculo

A alteração do nome não deve criar novo cargo nem alterar os vínculos existentes dos usuários.

### ~~RN-ORG-105 — Cargo somente em setor ativo~~ (descontinuada)

> **Descontinuada** por decisão de Eduardo Kipper de 2026-10-09, registrada na [TASK-DOC-043](../../09-tasks/documentacao/task-doc-043-documentar-o-menu-de-vinculos.md): o cargo é criado no catálogo, sem setor. A recusa de cargos em setor inativo fica na lista de cargos do setor, conforme a [FEAT-ORG-004](features/feat-org-004-vinculo-de-cargos-ao-setor.md). O identificador não deve ser reutilizado.

Texto original, mantido por histórico: um cargo somente pode ser criado quando estiver associado a um setor Ativo.

### RN-ORG-106 — Status inicial

Todo novo cargo deve ser criado inicialmente com status Ativo.

### RN-ORG-107 — Campos obrigatórios

O cadastro do cargo deve possuir, obrigatoriamente:

- código interno, gerado pelo SURA (`RN-ORG-109`);
- nome.

O cadastro do cargo não tem setor (`RN-ORG-201`). A tela de cadastro exige ao menos um perfil do cargo, mantido no Serviço de Usuários e gravado em duas etapas, conforme o [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](../../02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md). Fonte: decisão de Eduardo Kipper de 2026-10-09, registrada na [TASK-DOC-043](../../09-tasks/documentacao/task-doc-043-documentar-o-menu-de-vinculos.md).

Texto anterior, mantido por histórico: código interno, nome e setor.

### RN-ORG-108 — Descrição opcional

O cargo pode possuir descrição da função, sendo esse preenchimento opcional.

### RN-ORG-109 — Geração automática do código

O código interno do cargo deve ser gerado automaticamente pelo SURA, seguindo o padrão de identificação adotado pelo projeto.

### RN-ORG-110 — Código não reutilizável

O código interno do cargo deve ser único, permanente e não deve ser reutilizado para outro cargo.

## 9. Regras de Negócio — Vínculo Organizacional do Usuário

### RN-USER-01 — Uma única propriedade oficial

Todo usuário efetivado deve possuir apenas uma propriedade em seu vínculo organizacional oficial ativo.

### RN-USER-02 — Responsabilidade não cria vínculo de trabalho

Responsabilidades sobre outras propriedades não devem criar novos vínculos principais de trabalho.

### RN-USER-03 — Atuação eventual não altera propriedade oficial

Atuação eventual em outra propriedade não deve alterar automaticamente a propriedade oficial do usuário.

### RN-USER-04 — Extras fora do vínculo organizacional

Atividades eventuais ou extras realizadas em propriedade diferente não devem gerar novo vínculo organizacional no SURA.

### RN-USER-05 — Propriedade oficial prevalece

O SURA deve considerar como vínculo organizacional apenas a propriedade oficial de cadastro do usuário.

### RN-USER-06 — Extra não altera setor ou cargo

Atividades temporárias em outra propriedade não devem alterar automaticamente propriedade, setor ou cargo do vínculo oficial.

### RN-USER-07 — Um único setor oficial

Todo usuário efetivado deve possuir apenas um setor em seu vínculo organizacional oficial ativo.

### RN-USER-08 — Atuação eventual em outro setor

Atuação eventual em outro setor não deve criar novo vínculo organizacional nem alterar automaticamente o setor oficial.

### RN-USER-09 — Transferência encerra o setor anterior

Quando o usuário for transferido para outro setor, o vínculo anterior deve ser encerrado e preservado no histórico.

### RN-USER-10 — Um único cargo oficial

Todo usuário efetivado deve possuir apenas um cargo em seu vínculo organizacional oficial ativo.

### RN-USER-11 — Proibição de múltiplos vínculos oficiais

O sistema não deve permitir que o usuário possua simultaneamente mais de uma propriedade, mais de um setor ou mais de um cargo no vínculo organizacional oficial.

O usuário tem um único vínculo oficial ativo; os vínculos anteriores ficam encerrados no histórico. Fonte: decisão [DOC-069](https://suricatotask.lovable.app/decisoes), pergunta q4, do Tech Lead, confirmada em 2026-11-06 na aba Decisões do Suricato e registrada na [TASK-DOC-069](../../09-tasks/documentacao/task-doc-069-decidir-a-transferencia-em-lote-e-o-vinculo-do-colaborador.md). A decisão confirma o `officialLink` único do [Contrato OpenAPI de Usuários](../../04-contratos/openapi/usuarios.openapi.yaml) e a [FEAT-USER-005](../usuarios/features/feat-user-005-transferencia-de-usuario.md), aprovados, e o `users-api` da branch `dev`, em que `user_official_links` tem chave primária `user_id` e os vínculos encerrados ficam em `user_official_link_history`. Os "múltiplos vínculos" do [Modelo de Dados Conceitual Inicial](../../02-arquitetura/diagramas/modelo-de-dados-conceitual-inicial.md) e dos [Casos de uso de Estrutura Organizacional](casos-de-uso.md), ambos em revisão, não têm fonte aprovada; responsabilidades e atuação eventual em outra propriedade não criam vínculo (`RN-USER-02` a `RN-USER-08`). A revisão do Modelo de dados é da TASK-DOC-049.

### RN-USER-12 — Vínculo completo obrigatório

Todo usuário efetivado deve possuir obrigatoriamente um vínculo composto por: Propriedade + Setor + Cargo

### RN-USER-13 — Vínculo incompleto é inválido

O sistema não deve permitir efetivação ou manutenção de vínculo oficial com propriedade, setor ou cargo ausente.

### RN-USER-14 — Compatibilidade mínima

O setor deve possuir vínculo ativo com a propriedade selecionada e o cargo deve estar Ativo e pertencer ao setor selecionado.

## 10. Regras de Negócio — Alteração de Cargo

### RN-USER-15 — Alteração de cargo no mesmo setor

A alteração de cargo de um usuário dentro do mesmo setor deve encerrar o vínculo com o cargo anterior e registrar o novo cargo como ativo.

### RN-USER-16 — Propriedade e setor permanecem

A alteração de cargo dentro do mesmo setor não deve modificar propriedade nem setor.

### RN-USER-17 — Compatibilidade do novo cargo

O novo cargo deve estar Ativo e pertencer ao mesmo setor do usuário.

### RN-USER-18 — Histórico do cargo anterior

O cargo anterior deve permanecer preservado no histórico com seu período de vigência.

### RN-USER-19 — Motivo e responsável

A alteração de cargo deve registrar:

- data;
- motivo;
- usuário responsável pela operação.

### RN-USER-20 — Apenas um cargo ativo

Após a alteração, apenas o novo cargo deve permanecer como cargo oficial ativo.

## 11. Regras de Negócio — Transferências Organizacionais

> **Transferência vigente.** Pela `RN-USER-109` (seção 11.7), a transferência é imediata, sem aceite do destino e sem agendamento. Não se aplicam a ela o trecho "após a conclusão do fluxo de aceite" da `RN-USER-21`, o trecho "após aceite" da `RN-USER-26`, as `RN-USER-31` a `RN-USER-78`, no que dependem de envio, aceite, rejeição, reenvio, cancelamento ou agendamento, nem o fluxo de aceite citado na `RN-USER-80`. Essas regras têm recorte posterior, conforme a operação `transferUser` do [Contrato OpenAPI de Usuários](../../04-contratos/openapi/usuarios.openapi.yaml).
>
> As regras do fluxo de aceite e do agendamento ficam como recorte posterior, por decisão do executor da TASK-DOC-069 de 2026-11-13, sem serem descontinuadas.

### 11.1 Princípios gerais

### RN-USER-21 — Transferência entre propriedades

A transferência de um usuário para outra propriedade deve encerrar o vínculo anterior e criar novo vínculo com a propriedade de destino após a conclusão do fluxo de aceite.

### RN-USER-22 — Histórico do vínculo anterior

O vínculo anterior deve permanecer preservado integralmente no histórico.

### RN-USER-23 — Setor obrigatório no destino

Na transferência entre propriedades deve ser definido um setor Ativo e vinculado à propriedade de destino.

### RN-USER-24 — Cargo obrigatório no destino

Na transferência entre propriedades deve ser definido um cargo Ativo pertencente ao setor escolhido.

### RN-USER-25 — Único vínculo ativo após conclusão

Após a efetivação da transferência, o novo vínculo deve ser o único vínculo organizacional oficial ativo.

### 11.2 Transferência entre setores

### RN-USER-26 — Transferência entre setores

A transferência para outro setor dentro da mesma propriedade deve encerrar o vínculo com o setor e cargo anteriores e criar novo vínculo com o setor de destino após aceite.

### RN-USER-27 — Propriedade permanece a mesma

A propriedade não deve ser alterada quando a transferência ocorrer apenas entre setores da mesma propriedade.

### RN-USER-28 — Histórico do vínculo anterior

O vínculo anterior deve ser preservado no histórico, incluindo setor, cargo, período de vigência e motivo.

### RN-USER-29 — Novo cargo obrigatório

Na transferência de setor deve ser definido obrigatoriamente um cargo Ativo pertencente ao novo setor.

### RN-USER-30 — Novo vínculo oficial

Após a efetivação, o novo setor e o novo cargo devem compor o único vínculo oficial ativo.

### RN-USER-31 — Origem envia a transferência

A transferência entre setores deve ser enviada por responsável autorizado do setor de origem ao responsável autorizado do setor de destino.

### RN-USER-32 — Aceite obrigatório do destino

A transferência não deve ser efetivada antes do aceite de responsável autorizado do setor de destino.

### RN-USER-33 — Vínculo atual permanece enquanto pendente

Enquanto a transferência estiver pendente de análise ou aceite, o vínculo atual do usuário deve permanecer ativo e inalterado.

> Não se aplica à transferência imediata da `RN-USER-109`; recorte posterior, por decisão de 2026-11-13 (início da seção 11).

### RN-USER-34 — Destino pode revisar o novo vínculo

O responsável do setor de destino deve poder revisar e editar os dados referentes ao novo vínculo antes de aceitar a transferência.

> Não se aplica à transferência imediata da `RN-USER-109`; recorte posterior, por decisão de 2026-11-13 (início da seção 11).

### RN-USER-35 — Efetivação somente após aceite

Somente após o aceite do destino o vínculo anterior deve ser encerrado e o novo vínculo deve entrar em vigor.

### RN-USER-36 — Destino pode editar dados de destino

O responsável do setor de destino deve poder editar os dados do novo vínculo antes do aceite.

### RN-USER-37 — Destino pode alterar cargo sugerido

O responsável do destino pode alterar o cargo sugerido pela origem, desde que o cargo esteja Ativo e pertença ao setor de destino.

### RN-USER-38 — Restrição de edição

Durante a análise da transferência, o responsável do destino não deve alterar dados pessoais, vínculos históricos ou informações que não façam parte do novo vínculo organizacional.

### RN-USER-39 — Aceite produz efeito organizacional

A transferência somente deve produzir efeito após o aceite do destino e na data definida para efetivação.

### RN-USER-40 — Rejeição pelo destino

O responsável do setor de destino deve poder rejeitar a solicitação de transferência.

### RN-USER-41 — Motivo obrigatório na rejeição

A rejeição da transferência deve exigir motivo obrigatório.

### RN-USER-42 — Rejeição preserva vínculo atual

Quando a transferência for rejeitada, o vínculo atual do usuário deve permanecer ativo e inalterado.

### RN-USER-43 — Rejeição retorna à origem

A rejeição deve retornar à origem com o motivo informado.

### RN-USER-44 — Histórico da rejeição

O sistema deve preservar no histórico:

- solicitação;
- origem;
- destino;
- responsáveis envolvidos;
- decisão;
- data;
- motivo da rejeição.

### RN-USER-45 — Reenvio após rejeição

Uma transferência rejeitada pode ser corrigida e reenviada pela origem.

### RN-USER-46 — Ajustes antes do reenvio

Antes do reenvio, a origem pode ajustar:

- setor de destino;
- cargo sugerido;
- justificativa;
- demais dados do novo vínculo permitidos.

### RN-USER-47 — Histórico do reenvio

O reenvio não deve apagar a tentativa anterior.

### RN-USER-48 — Novo aceite obrigatório

Cada reenvio deve passar por nova análise e novo aceite do destino.

### 11.3 Transferência entre propriedades — fluxo de aceite

### RN-USER-49 — Solicitação da origem

A transferência entre propriedades deve ser iniciada por responsável autorizado da origem e submetida ao responsável autorizado do destino.

### RN-USER-50 — Vínculo permanece ativo enquanto pendente

Enquanto a transferência aguardar análise, o vínculo atual do usuário deve permanecer ativo e inalterado.

> Não se aplica à transferência imediata da `RN-USER-109`; recorte posterior, por decisão de 2026-11-13 (início da seção 11).

### RN-USER-51 — Destino revisa novo vínculo

O destino deve poder revisar e editar os dados referentes ao novo vínculo antes do aceite.

> Não se aplica à transferência imediata da `RN-USER-109`; recorte posterior, por decisão de 2026-11-13 (início da seção 11).

### RN-USER-52 — Destino define setor e cargo válidos

O destino deve definir:

- setor Ativo vinculado à propriedade de destino;
- cargo Ativo pertencente ao setor selecionado.

### RN-USER-53 — Destino pode alterar proposta da origem

O destino pode alterar o setor ou cargo inicialmente sugeridos antes do aceite.

### RN-USER-54 — Aceite obrigatório

A transferência entre propriedades somente deve ser efetivada após o aceite do destino.

### RN-USER-55 — Encerramento do vínculo anterior

Após a efetivação, o vínculo anterior deve ser encerrado e preservado no histórico, e o novo vínculo deve se tornar o único vínculo organizacional oficial ativo.

### RN-USER-56 — Rejeição pelo destino

O destino pode rejeitar a transferência, sendo obrigatório informar motivo.

### RN-USER-57 — Rejeição mantém vínculo atual

Quando a transferência for rejeitada, o vínculo atual do usuário deve permanecer inalterado.

### RN-USER-58 — Reenvio

Uma transferência rejeitada pode ser ajustada e reenviada, devendo passar por nova análise e novo aceite.

### RN-USER-59 — Histórico completo da transferência

O histórico da transferência deve preservar, no mínimo:

- propriedade de origem;
- propriedade de destino;
- setor e cargo propostos;
- alterações realizadas pelo destino;
- responsáveis envolvidos;
- datas;
- decisões;
- rejeições;
- motivos;
- reenvios.

### RN-USER-60 — Cancelamento pela origem antes do aceite

Enquanto a transferência ainda não tiver sido aceita, o responsável autorizado pela origem pode cancelá-la.

### RN-USER-61 — Motivo obrigatório no cancelamento da origem

O cancelamento antes do aceite deve exigir motivo obrigatório.

### RN-USER-62 — Cancelamento não altera vínculo

O cancelamento da solicitação não deve alterar o vínculo atual do usuário.

### RN-USER-63 — Histórico do cancelamento

O sistema deve preservar o cancelamento, incluindo motivo, data e responsável.

### 11.4 Efetivação imediata ou agendada

### RN-USER-64 — Tipo de efetivação

A solicitação de transferência deve permitir definir a efetivação como:

- Imediata; ou
- Agendada para data futura.

### RN-USER-65 — Transferência imediata

Quando a transferência for definida como imediata, o novo vínculo deve entrar em vigor após o aceite do destino.

### RN-USER-66 — Transferência agendada

Quando houver data futura, o aceite do destino deve aprovar a transferência, mas o vínculo atual deve permanecer ativo até a data programada.

### RN-USER-67 — Efetivação na data programada

Na data programada, o vínculo anterior deve ser encerrado e o novo vínculo deve passar a ser o vínculo oficial ativo, desde que continue válido.

### RN-USER-68 — Datas registradas

O histórico deve registrar separadamente:

- data da solicitação;
- data do aceite;
- data efetiva da transferência.

### RN-USER-69 — Revalidação antes da efetivação

Antes de efetivar uma transferência agendada, o sistema deve validar novamente a compatibilidade e disponibilidade do vínculo de destino.

### RN-USER-70 — Impedimentos na data programada

A transferência agendada não deve ser efetivada quando, na data prevista:

- a propriedade de destino estiver Inativa;
- o vínculo Setor × Propriedade estiver encerrado/inativo;
- o cargo selecionado estiver Inativo.

### RN-USER-71 — Vínculo atual permanece em caso de impedimento

Quando a transferência agendada não puder ser efetivada, o vínculo atual deve permanecer ativo e inalterado.

### RN-USER-72 — Pendência para regularização

A transferência impedida deve permanecer pendente para regularização, com registro do motivo no histórico.

### 11.5 Cancelamento após aceite

### RN-USER-73 — Cancelamento antes do aceite

Antes do aceite, o cancelamento pode ser realizado pela origem.

### RN-USER-74 — Cancelamento após aceite

Após o aceite e antes da efetivação, somente o responsável autorizado pelo destino que aceitou a transferência pode cancelá-la.

### RN-USER-75 — Motivo obrigatório após aceite

O cancelamento após aceite deve exigir motivo obrigatório.

### RN-USER-76 — Vínculo permanece inalterado

Quando uma transferência aceita for cancelada antes da efetivação, o vínculo atual do usuário deve permanecer ativo e inalterado.

### RN-USER-77 — Histórico de aceite e cancelamento

O histórico deve preservar:

- aceite anterior;
- cancelamento posterior;
- motivo;
- data;
- responsável.

### RN-USER-78 — Origem deve ser informada

A origem deve ser informada quando uma transferência anteriormente aceita for cancelada pelo destino.

### 11.6 Transferência já efetivada

### RN-USER-79 — Transferência efetivada não é desfeita

Uma transferência já efetivada não deve ser revertida ou apagada como se nunca tivesse ocorrido.

### RN-USER-80 — Retorno exige nova transferência

Quando um usuário precisar retornar à propriedade ou setor anterior depois de uma transferência já efetivada, o sistema deve exigir a criação de uma nova transferência, seguindo novamente o fluxo de solicitação, análise, aceite e efetivação.

### RN-USER-81 — Histórico de todas as movimentações

O histórico deve preservar separadamente cada transferência concluída, permitindo reconstruir toda a trajetória organizacional do usuário.

### 11.7 Transferência imediata e convites

### RN-USER-108 — Convite não é transferido

O usuário em situação de convite — convidado, convite expirado ou convite cancelado — não é transferido, nem sozinho nem junto com outros colaboradores. Para que o convidado trabalhe em outro vínculo, o convite pendente é cancelado e um novo convite é enviado, conforme a [FEAT-USER-012](../usuarios/features/feat-user-012-convite-de-funcionario.md).

Fonte: decisão [DOC-069](https://suricatotask.lovable.app/decisoes), pergunta q2, do Tech Lead, confirmada em 2026-11-06 na aba Decisões do Suricato e registrada na [TASK-DOC-069](../../09-tasks/documentacao/task-doc-069-decidir-a-transferencia-em-lote-e-o-vinculo-do-colaborador.md): o convite "permanece na propriedade/setor/cargo" e é cancelado na inativação ou na retirada do vínculo. A regra é coerente com a operação `transferUser` do [Contrato OpenAPI de Usuários](../../04-contratos/openapi/usuarios.openapi.yaml), aprovado, que recusa o convite com `USER_INVALID_STATE` por decisão do Tech Lead de 2026-10-23; com a FEAT-USER-012, aprovada, que prevê o cancelamento e o novo convite; com a `RN-ORG-16` e a `RN-ORG-58`, por decisão do Tech Lead de 2026-10-07; e com o `users-api` da branch `dev`. A [TASK-ORG-034](../../09-tasks/frontend/task-org-034-atualizar-colaboradores-vinculados-e-transferencia.md) lista os convites pendentes na tela de colaboradores vinculados, mas não define que eles sejam transferidos.

A tela de colaboradores vinculados da propriedade mostra os convites pendentes num bloco separado, fora da seleção, com o aviso de que serão cancelados ao inativar a propriedade, por decisão da UX/UI na [DEC-075](https://suricatotask.lovable.app/decisoes) q2, aplicada na [SPEC-018 — Transferência de colaboradores](../../../specs/018-transferencia-de-colaboradores/spec.md).

### RN-USER-109 — Transferência imediata

A transferência de propriedade ou de setor é imediata: o vínculo anterior é encerrado e preservado no histórico, e o novo vínculo passa a valer na própria operação, sem aceite do destino e sem agendamento.

Fonte: decisão [DOC-069](https://suricatotask.lovable.app/decisoes), pergunta q3, do Tech Lead, confirmada em 2026-11-06 na aba Decisões do Suricato e registrada na [TASK-DOC-069](../../09-tasks/documentacao/task-doc-069-decidir-a-transferencia-em-lote-e-o-vinculo-do-colaborador.md). A decisão confirma a do Tech Lead de 2026-10-06 registrada na operação `transferUser` do [Contrato OpenAPI de Usuários](../../04-contratos/openapi/usuarios.openapi.yaml), aprovado, cujo `TransferInput` não tem data de efetivação; a seção 12 da [Especificação de UX/UI de Usuários](../../05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-usuarios.md), aprovada; e a implementação da [TASK-USER-017](../../09-tasks/backend/task-user-017-transferir-usuario.md). As regras do fluxo de aceite e do agendamento ficam como recorte posterior, por decisão do executor da TASK-DOC-069 de 2026-11-13.

> A transferência de vários colaboradores, prevista na pergunta q1 da [DOC-069](https://suricatotask.lovable.app/decisoes), usa N chamadas de `transferUser`, sem atomicidade entre elas, por decisão do executor da TASK-DOC-069 de 2026-11-13.

## 12. Regras de Negócio — Inativação e Reativação do Usuário

### RN-USER-82 — Inativação encerra o vínculo oficial

Ao inativar um usuário, o sistema deve encerrar automaticamente seu vínculo organizacional oficial ativo Propriedade + Setor + Cargo.

### RN-USER-83 — Histórico do vínculo encerrado

O histórico deve preservar, no mínimo, propriedade, setor, cargo, data de início, data de encerramento e motivo da inativação.

### RN-USER-84 — Usuário deixa de contar como ativo

Após a inativação, o usuário não deve ser considerado ocupante ativo da propriedade, do setor ou do cargo anteriormente vinculados.

### RN-ORG-111 — Responsabilidades do usuário inativado

A inativação do usuário deve encerrar suas responsabilidades organizacionais ativas, preservando o histórico.

### RN-USER-85 — Proteção do último responsável obrigatório

Quando a inativação do usuário deixaria uma propriedade Ativa sem responsável ativo, a inativação deve ser bloqueada até que outro responsável seja definido.

### RN-USER-86 — Reativação não restaura vínculo

A reativação de um usuário não deve restaurar automaticamente seu vínculo organizacional anterior.

### RN-USER-87 — Novo vínculo obrigatório na reativação

Para reativar o usuário como efetivo, deve ser definido novo vínculo válido Propriedade + Setor + Cargo, podendo coincidir ou não com o vínculo histórico anterior.

### RN-ORG-112 — Reativação não restaura responsabilidades

Responsabilidades encerradas pela inativação não devem ser restauradas automaticamente. Qualquer nova atribuição deve ocorrer de forma explícita.

A reativação de usuário entra no MVP, pela decisão DOC-072 de Eduardo Kipper, de 2026-11-06, registrada no [ADR-034 — Edição de usuário por terceiros e reativação no MVP](../../02-arquitetura/adrs/ADR-034-edicao-de-usuario-por-terceiros-e-reativacao-no-mvp.md). Ela é especificada na [FEAT-USER-015 — Reativação de usuário](../usuarios/features/feat-user-015-reativacao-de-usuario.md), e as `RN-USER-86`, `RN-USER-87` e `RN-ORG-112` valem para ela.

A situação de volta, o acesso, a permissão, os perfis e a operação foram decididos no [ADR-056 — Reativação de usuário](../../02-arquitetura/adrs/ADR-056-reativacao-de-usuario.md): o usuário volta ativo — ou com o cadastro pendente, se foi inativado antes de concluir o autocadastro —, com o novo vínculo, os perfis do novo cargo e uma nova senha temporária, por `reactivateUser` do [Contrato OpenAPI de Usuários](../../04-contratos/openapi/usuarios.openapi.yaml), com a permissão `users.users.reactivate`, sem escopo. A lista restritiva da [FEAT-USER-006](../usuarios/features/feat-user-006-inativacao-de-usuario.md) não impede a reativação no MVP, porque ainda não existe ([SPEC-016](../../../specs/016-edicao-e-reativacao-de-usuario/spec.md), FR-013).

## 13. Regras de Negócio — Gestor Organizacional

### RN-ORG-113 — Gestor derivado da estrutura

O gestor organizacional de um usuário não deve ser cadastrado como relação independente e livre entre dois usuários. Ele deve ser derivado das responsabilidades principais existentes na estrutura.

### RN-ORG-114 — Gestor pelo setor

Quando o Setor × Propriedade do usuário possuir responsável específico principal, esse responsável deve ser considerado o gestor organizacional padrão dos usuários daquela combinação. Ele não é gestor de si mesmo: o gestor dele segue a `RN-ORG-115` (`DEC-093`, na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes)).

### RN-ORG-115 — Gestor pela propriedade

Quando o Setor × Propriedade não possuir responsável específico principal, o responsável principal da propriedade deve ser considerado o gestor organizacional padrão dos usuários daquele setor. O responsável principal da propriedade também é o gestor organizacional do responsável específico principal de cada Setor × Propriedade (`DEC-093`).

### RN-ORG-116 — Responsáveis adicionais não substituem o gestor

Responsáveis adicionais da propriedade ou do setor não devem substituir automaticamente o responsável principal na relação de gestão.

### RN-ORG-117 — Alteração de principal altera a referência

A alteração explícita do responsável principal deve atualizar a referência organizacional dos usuários abrangidos, preservando o histórico da mudança.

### RN-ORG-118 — Transferência atualiza a referência do usuário

Após a efetivação de uma transferência, o gestor organizacional do usuário deve ser determinado pela estrutura do destino: principal do Setor × Propriedade, quando houver, ou principal da propriedade, quando não houver.

### RN-ORG-119 — Gestor não depende do cargo

O nome ou nível aparente do cargo não deve determinar quem é o gestor do usuário.

## 14. Referência de Abrangência Organizacional para Perfis e Permissões

As regras desta seção registram conceitos já validados que serão detalhados funcionalmente no documento de Perfis e Permissões. Elas não criam responsabilidade local sobre propriedades.

### RN-ORG-120 — Modalidades de abrangência

A abrangência organizacional de acesso poderá utilizar uma das seguintes modalidades:

- uma ou mais propriedades específicas;
- Todos os hotéis;
- Todas as propriedades.

### RN-ORG-121 — Propriedades específicas

Quando a abrangência for composta por propriedades específicas, somente as propriedades explicitamente selecionadas devem fazer parte do escopo.

### RN-ORG-122 — Escopo específico é fixo

Novas propriedades cadastradas posteriormente não devem entrar automaticamente em uma seleção de propriedades específicas já existente.

### RN-ORG-123 — Todos os hotéis

Todos os hotéis deve ser tratado como escopo dinâmico que abrange todas as propriedades classificadas como hotel, atuais e futuras.

### RN-ORG-124 — Todas as propriedades

Todas as propriedades deve ser tratado como escopo dinâmico que abrange todas as propriedades organizacionais, atuais e futuras, independentemente do tipo.

### RN-ORG-125 — Escopos não são propriedades

Todos os hotéis e Todas as propriedades não devem existir como registros fictícios no cadastro de propriedades.

### RN-ORG-126 — Modalidade única

Uma mesma configuração de abrangência deve utilizar somente uma modalidade por vez. Não deve ser permitido combinar propriedades específicas com Todos os hotéis ou Todas as propriedades, nem combinar os dois escopos dinâmicos entre si.

### RN-ORG-127 — Alteração de abrangência

A alteração da abrangência deve encerrar a configuração anterior e registrar a nova, preservando histórico da vigência de cada configuração.

### RN-ORG-128 — Abrangência não cria responsabilidade

Usuários com abrangência Todos os hotéis, Todas as propriedades ou propriedades específicas não devem ser transformados automaticamente em responsáveis locais das propriedades abrangidas.

### RN-ORG-129 — Não exibição como responsável local

Usuários com abrangência dinâmica não devem aparecer na lista de responsáveis locais de cada propriedade, salvo quando também possuírem responsabilidade explícita sobre uma propriedade específica.

### RN-ORG-130 — Responsável principal preservado

A abrangência organizacional não deve alterar o responsável principal ou os responsáveis adicionais cadastrados diretamente nas propriedades e setores.

## 15. Regras de Negócio — Compatibilidade e Integridade dos Vínculos

### RN-USER-88 — Compatibilidade do vínculo organizacional

Um vínculo organizacional somente deve ser considerado válido quando a combinação Propriedade + Setor + Cargo atender simultaneamente às regras de compatibilidade definidas para a Estrutura Organizacional.

### RN-USER-89 — Status válido da propriedade

A propriedade deve estar com status Ativa.

### RN-USER-90 — Propriedade inativa

Uma propriedade Inativa não deve aceitar criação de novo vínculo organizacional.

### RN-USER-91 — Setor ativo

O setor deve estar com status Ativo.

### RN-USER-92 — Setor × Propriedade ativo

Deve existir vínculo ativo Setor × Propriedade entre o setor e a propriedade selecionados.

### RN-USER-93 — Cargo ativo

O cargo deve estar com status Ativo.

### RN-USER-94 — Cargo pertence ao setor

O cargo selecionado deve pertencer obrigatoriamente ao setor informado no vínculo.

### RN-USER-95 — Bloqueio da operação inválida

Quando qualquer condição de compatibilidade não for atendida, o sistema deve impedir criação, alteração ou transferência do vínculo e informar a incompatibilidade que precisa ser corrigida.

### RN-ORG-131 — Elegibilidade para nova responsabilidade

Somente usuários com status Ativo podem receber uma nova responsabilidade organizacional.

### RN-ORG-132 — Usuários não elegíveis

Usuários Inativos, Bloqueados ou Pendentes não devem ser definidos como novos responsáveis por propriedade ou Setor × Propriedade.

### RN-ORG-133 — Responsabilidade de setor exige estrutura válida

Para atribuir responsabilidade sobre um setor deve existir vínculo Setor × Propriedade ativo para aquela combinação.

### RN-ORG-134 — Preservação da compatibilidade estrutural

O sistema não deve permitir alterações na Estrutura Organizacional que deixem usuários ativos com vínculos incompatíveis ou incompletos.

### RN-ORG-135 — Validação prévia de impactos

Antes de concluir alteração estrutural em propriedade, Setor × Propriedade, setor, cargo ou responsabilidade, o sistema deve verificar impactos sobre usuários e processos dependentes.

### RN-ORG-136 — Usuários ativos bloqueiam alterações incompatíveis

O sistema não deve concluir inativação, desvinculação ou alteração estrutural quando existirem usuários ativos que passariam a possuir vínculo inválido.

### RN-ORG-137 — Processos pendentes bloqueiam alterações incompatíveis

Também devem impedir a alteração, quando dependentes da estrutura afetada, processos em andamento como:

- convites pendentes;
- transferências aguardando análise ou aceite;
- transferências já aceitas e ainda não efetivadas;
- transferências agendadas.

As transferências aguardando análise ou aceite, aceitas e ainda não efetivadas ou agendadas não impedem a inativação de propriedade, de setor e de cargo, a retirada de setor do tipo de propriedade nem a retirada de cargo da lista de cargos do setor. Fonte: decisão de Guilherme Fischer de 2026-10-31, registrada na [TASK-DOC-066](../../09-tasks/documentacao/task-doc-066-bloqueios-de-inativacao-e-de-retirada-de-vinculo.md). Motivo: a transferência é imediata, conforme a operação `transferUser` do [Contrato OpenAPI de Usuários](../../04-contratos/openapi/usuarios.openapi.yaml), por decisão de Eduardo Kipper de 2026-10-06, e não há transferência pendente que possa impedir essas operações. Se a transferência com aceite ou agendada vier a ser adotada, a efetivação segue a revalidação das `RN-USER-69` a `RN-USER-72`. Opção não escolhida: as transferências pendentes impedirem essas cinco operações.

### RN-ORG-138 — Regularização obrigatória

Antes da alteração estrutural, os registros ou processos impactados devem ser transferidos, ajustados, redirecionados, cancelados, encerrados ou inativados, conforme a natureza do caso.

### RN-ORG-139 — Proibição de inconsistência automática

O sistema não deve concluir uma alteração estrutural deixando usuários, convites, transferências, responsabilidades ou outros vínculos apontando para combinação que deixou de ser válida.

### RN-ORG-140 — Informação do impedimento

Quando a operação for bloqueada, o sistema deve informar que existem dependências a regularizar antes da conclusão.

### RN-ORG-141 — Aplicação transversal

As regras de integridade devem ser aplicadas de forma consistente às operações de inativação, desvinculação, transferência, alteração de cargo, alteração de setor, alteração de propriedade e encerramento de responsabilidades.

## 16. Regras de Negócio — Vínculos Inconsistentes já Existentes

### RN-USER-96 — Identificação de vínculo inconsistente

Quando o sistema identificar que um usuário possui vínculo organizacional que não atende às regras atuais de compatibilidade, o usuário deve ser sinalizado como possuindo inconsistência organizacional.

### RN-USER-97 — Visibilidade da inconsistência

A inconsistência deve aparecer no cadastro do usuário e nas consultas administrativas pertinentes, indicando qual elemento está incompatível.

### RN-USER-98 — Não correção automática

O sistema não deve alterar automaticamente propriedade, setor, cargo ou outro componente do vínculo para tentar corrigir a inconsistência.

### RN-USER-99 — Responsável pela regularização

O responsável organizacional competente deve providenciar a regularização da inconsistência.

### RN-USER-100 — Autocorreção quando o próprio usuário for responsável

Caso o próprio usuário inconsistente seja o responsável competente pela regularização, ele pode corrigir o próprio vínculo, desde que possua a permissão de sistema necessária.

### RN-USER-101 — Formas de regularização

A correção deve ocorrer por meio de alteração válida do vínculo, ajustando propriedade, setor ou cargo conforme a causa identificada.

### RN-USER-102 — Preservação histórica da correção

A regularização não deve apagar o vínculo inconsistente anterior. O sistema deve preservar o estado anterior, a inconsistência identificada, a correção realizada, data/hora e usuário responsável.

### RN-USER-103 — Encerramento da sinalização

Após a regularização, o usuário deixa de ser apresentado como inconsistente, permanecendo a ocorrência registrada no histórico e na auditoria.

### RN-USER-104 — Manutenção da conta ativa

A identificação de inconsistência não deve inativar nem bloquear automaticamente a conta do usuário.

### RN-USER-105 — Restrição das operações dependentes

Enquanto o vínculo estiver inconsistente, o sistema deve impedir operações que dependam diretamente da combinação organizacional inválida até sua regularização.

### RN-USER-106 — Proibição de inferência automática

O sistema não deve presumir ou selecionar automaticamente propriedade, setor ou cargo para substituir informações incompatíveis.

### RN-USER-107 — Acesso durante a inconsistência

A inconsistência organizacional, por si só, não deve retirar todo o acesso do usuário. As autorizações continuam determinadas por Perfis e Permissões, respeitando as limitações decorrentes do vínculo inválido.

### RN-ORG-142 — Independência entre vínculo e responsabilidade

A inconsistência no vínculo organizacional oficial de um usuário não deve, por si só, encerrar ou suspender responsabilidades organizacionais válidas que ele possua.

### RN-ORG-143 — Validação independente

A validade do vínculo oficial e a validade das responsabilidades organizacionais devem ser verificadas separadamente.

### RN-ORG-144 — Inconsistência da própria responsabilidade

Caso a responsabilidade em si se torne inválida, ela deve ser tratada conforme as regras gerais de integridade e regularização.

### RN-ORG-145 — Inativação continua tendo efeito

A independência entre vínculo e responsabilidade não altera a regra de que a inativação do usuário encerra suas responsabilidades, respeitando a proteção contra propriedade sem responsável obrigatório.

## 17. Regras de Negócio — Histórico e Auditoria Funcional

### RN-ORG-146 — Rastreabilidade das alterações

Toda alteração que modifique a Estrutura Organizacional deve possuir rastreabilidade, preservando o estado anterior e o novo estado quando aplicável.

### RN-ORG-147 — Identificação da operação

O registro de auditoria funcional deve identificar, no mínimo, data e hora, usuário responsável pela ação, tipo de operação e registro afetado.

### RN-ORG-148 — Antes e depois

Nas alterações de dados, o sistema deve registrar os valores anteriores e os novos valores, permitindo identificar o que foi modificado.

### RN-ORG-149 — Motivo

Quando a regra de negócio exigir justificativa ou motivo, essa informação deve integrar o histórico da operação.

### RN-ORG-150 — Operações abrangidas

Devem possuir histórico, quando aplicável, operações relacionadas a propriedades, setores, Setor × Propriedade, cargos, vínculos, responsáveis, transferências, inativações, reativações e correções de inconsistências.

### RN-ORG-151 — Histórico imutável funcionalmente

Registros históricos não devem ser alterados ou excluídos por usuários por meio das funcionalidades normais do sistema.

### RN-ORG-152 — Encerramento em vez de sobrescrita

Quando uma informação possuir vigência, sua substituição deve encerrar o período anterior e iniciar o novo, em vez de apagar ou sobrescrever o passado.

### RN-ORG-153 — Consultas comuns

A simples visualização ou consulta da Estrutura Organizacional não deve gerar registro no histórico funcional do cadastro consultado.

### RN-ORG-154 — Separação de logs de segurança

Visualizações, autenticações, acesso a informações sensíveis e outros eventos de segurança, quando precisarem ser registrados, devem ser tratados por mecanismos transversais de auditoria e segurança do SURA.

### RN-ORG-155 — Operações bloqueadas

Tentativas impedidas pelas validações de negócio, sem alteração efetiva dos dados, não devem ser registradas no histórico funcional do registro afetado.

### RN-ORG-156 — Log técnico de bloqueios

Quando houver necessidade de rastrear tentativas bloqueadas para segurança ou diagnóstico, esse registro deve ocorrer em mecanismo técnico separado do histórico funcional.

### RN-ORG-157 — Retenção por tempo indeterminado

Os registros históricos da Estrutura Organizacional devem ser preservados por tempo indeterminado.

### RN-ORG-158 — Ausência de exclusão funcional

O SURA não deve disponibilizar funcionalidade de exclusão de histórico aos usuários, independentemente do perfil funcional.

### RN-ORG-159 — Exclusão técnica excepcional

Eventual exclusão física somente poderá ocorrer por intervenção técnica de profissionais autorizados com acesso à infraestrutura ou banco de dados, fora do fluxo funcional normal do SURA.

### RN-ORG-160 — Histórico permanente como regra de negócio

A possibilidade técnica excepcional não altera a regra funcional: para o sistema e para o negócio, o histórico deve ser considerado permanente e preservado por tempo indeterminado.

## 18. Regras de Negócio — Consultas e Visualizações

### RN-ORG-161 — Priorização da situação atual

As consultas da Estrutura Organizacional devem apresentar prioritariamente a composição e os vínculos atualmente vigentes.

### RN-ORG-162 — Histórico separado

Informações encerradas, vínculos anteriores e responsáveis anteriores devem permanecer disponíveis em área própria de histórico, conforme autorização.

### RN-ORG-163 — Consulta de propriedade

A consulta de uma propriedade deve permitir visualizar seus dados atuais, status, responsáveis, setores vinculados, usuários ativos e eventuais inconsistências ou processos que demandem tratamento.

### RN-ORG-164 — Consulta de Setor × Propriedade

A consulta deve apresentar situação do vínculo, responsáveis específicos, usuários ativos e cargos pertencentes ao setor disponíveis para aquela estrutura.

### RN-ORG-165 — Consulta de cargo

Deve ser possível consultar dados do cargo, setor ao qual pertence, situação atual e usuários ativos que atualmente o ocupam.

### RN-ORG-166 — Consulta de setor global

Deve ser possível consultar o setor global e identificar em quais propriedades ele possui vínculo ativo.

### RN-ORG-167 — Registros inativos nas listagens

Registros Inativos devem permanecer consultáveis, mas não devem ser apresentados por padrão nas listagens operacionais. Exceção: as listas principais das telas Propriedades, Setores e Cargos apresentam os Inativos por padrão, porque o filtro de situação delas começa em "Todas" (`RN-ORG-169` e `RN-ORG-170`). Nas demais listagens, como a de usuários e as listas de seleção de setores, cargos e perfis, inclusive as do menu Vínculos, os Inativos continuam fora do padrão. Fonte: decisão de Bianca Volpato e Eduardo Kipper de 2026-10-28, registrada na [TASK-DOC-057](../../09-tasks/documentacao/task-doc-057-filtro-de-situacao-e-status-multiplo-nas-listagens.md); a delimitação às listas principais, sem as listas de seleção, é decisão de Bianca Volpato de 2026-10-28.

### RN-ORG-168 — Filtro por situação

As listagens devem permitir filtrar registros por status, inclusive para localização de registros inativos.

### RN-ORG-169 — Filtro de situação da listagem de propriedades

Na listagem de propriedades, o filtro de situação começa em "Todas", que traz as propriedades de todas as situações, inclusive as Inativas. As opções "Ativas" e "Inativas" restringem a listagem a uma situação; o filtro aceita uma situação por vez. A ordem padrão é alfabética por nome, sem prioridade por situação. Fonte: decisões do Tech Lead e da UX/UI de 2026-10-28 (DOC-057 q1) e do Tech Lead de 2026-10-28 (DOC-057 q3, uma situação por vez), 2026-11-06 (DOC-057 q2, sem Em implantação no filtro e nos selos) e 2026-11-16 (DEC-012, "Todas" como `status=all`), registradas na [TASK-DOC-057](../../09-tasks/documentacao/task-doc-057-filtro-de-situacao-e-status-multiplo-nas-listagens.md); a ordem, pela decisão de 2026-10-29 registrada na [TASK-DOC-056](../../09-tasks/documentacao/task-doc-056-padroes-transversais-das-telas-revisadas.md).

Texto anterior, mantido por histórico: "Propriedades operacionais por padrão" — na listagem de propriedades devem ser priorizadas Em implantação e Ativas. As Inativas devem aparecer mediante filtro.

### RN-ORG-170 — Filtro de situação das listagens de setores e cargos

Nas listas de setores e de cargos, o filtro de situação começa em "Todas", que traz os Ativos e os Inativos, e as opções "Ativas" e "Inativas" restringem a listagem a uma situação; o filtro aceita uma situação por vez. A ordem padrão é alfabética por nome, sem prioridade por situação. Nas listas de seleção, os Inativos continuam fora por padrão (`RN-ORG-167`). Fonte: as mesmas decisões da `RN-ORG-169`.

Texto anterior, mantido por histórico: "Setores e cargos operacionais por padrão" — setores e cargos Ativos devem ser priorizados nas consultas operacionais; os Inativos permanecem disponíveis mediante filtro.

### RN-ORG-171 — Vínculos encerrados

Vínculos encerrados não devem ser misturados aos vínculos vigentes nas consultas principais, permanecendo acessíveis pelo histórico ou filtros específicos.

## 19. Regras de Negócio — Relatórios e Exportações

### RN-ORG-172 — Relatórios organizacionais

O sistema deve disponibilizar consultas e relatórios para análise da composição da Estrutura Organizacional conforme as autorizações do usuário.

### RN-ORG-173 — Usuários por propriedade

Deve ser possível consultar e gerar relatório dos usuários vinculados a uma propriedade.

### RN-ORG-174 — Usuários por setor

Deve ser possível consultar e gerar relatório dos usuários vinculados a determinado setor, considerando a propriedade quando necessário.

### RN-ORG-175 — Usuários por cargo

Deve ser possível consultar e gerar relatório dos usuários que ocupam determinado cargo.

### RN-ORG-176 — Setores por propriedade

Deve ser possível consultar os setores atualmente vinculados a cada propriedade.

### RN-ORG-177 — Responsáveis por propriedade

Deve ser possível consultar responsáveis principais e adicionais cadastrados diretamente nas propriedades.

### RN-ORG-178 — Responsáveis por Setor × Propriedade

Deve ser possível consultar responsáveis específicos de cada combinação Setor × Propriedade.

### RN-ORG-179 — Inconsistências organizacionais

Deve existir consulta ou relatório para identificar usuários com inconsistências organizacionais pendentes de regularização.

### RN-ORG-180 — Filtros

Os relatórios devem permitir filtros compatíveis com a informação consultada, como propriedade, setor, cargo, status e demais critérios aplicáveis.

### RN-ORG-181 — Situação atual por padrão

Relatórios operacionais devem considerar prioritariamente registros e vínculos vigentes. Registros inativos ou encerrados devem ser obtidos por filtros ou consultas históricas.

### RN-ORG-182 — Exportação

Os resultados devem poder ser exportados. No MVP, a exportação é em CSV, no formato do [ADR-018 — Exportação CSV direta e localizada](../../02-arquitetura/adrs/ADR-018-exportacao-csv-direta-localizada.md), e existe somente no relatório de setores. Fonte: ADR-018, aplicado às regras por decisão de Eduardo Kipper de 2026-10-13, registrada na [TASK-DOC-042](../../09-tasks/documentacao/task-doc-042-conciliar-estrutura-organizacional-com-as-decisoes-do-mvp.md).

Texto anterior, mantido por histórico: os resultados devem poder ser exportados nos formatos disponibilizados pelo padrão do SURA, incluindo Excel e PDF, quando aplicável.

> **PENDENTE:** definir os formatos de exportação dos demais relatórios, inclusive Excel e PDF, previstos no texto anterior desta regra.

### RN-ORG-183 — Respeito às autorizações

A visualização, geração e exportação devem respeitar Perfis e Permissões e não devem, por si só, ampliar o acesso do usuário.

### RN-ORG-184 — Consulta histórica por data

O sistema deve permitir consultar a composição da Estrutura Organizacional correspondente a uma data passada informada pelo usuário.

### RN-ORG-185 — Reconstrução temporal

A consulta histórica deve utilizar as vigências preservadas para reconstruir a situação existente na data selecionada.

### RN-ORG-186 — Elementos da fotografia histórica

Quando aplicável, a fotografia histórica deve permitir identificar, na data consultada:

- situação da propriedade;
- setores vinculados;
- usuários vinculados;
- setor e cargo ocupados por cada usuário;
- responsáveis principais e adicionais;
- responsáveis específicos de Setor × Propriedade;
- demais vínculos organizacionais vigentes naquele momento.

### RN-ORG-187 — Separação da situação atual

A fotografia histórica deve ser apresentada explicitamente como consulta de uma data passada e não deve alterar nem se misturar à estrutura atual.

### RN-ORG-188 — Exportação histórica

A fotografia histórica deve poder ser exportada conforme os formatos disponibilizados pelo SURA e as autorizações do usuário.

### RN-ORG-189 — Nomenclatura histórica

A fotografia histórica deve apresentar os nomes de propriedades, setores, cargos e demais elementos conforme estavam vigentes na data consultada, sem substituir nomenclaturas antigas pelos nomes atuais.

## 20. Regras de Negócio — Hierarquia Organizacional já Confirmadas

Esta seção contém somente as regras de hierarquia já validadas. Os casos de uso de hierarquia ainda não estão totalmente concluídos e as pendências aparecem na seção final.

### RN-ORG-190 — Formação da hierarquia

A hierarquia organizacional deve ser construída a partir das responsabilidades principais definidas na Estrutura Organizacional, e não pelo nome ou nível aparente dos cargos.

### RN-ORG-191 — Responsável principal da propriedade

O responsável principal da propriedade deve representar o nível de referência da propriedade na hierarquia.

### RN-ORG-192 — Responsável principal do setor

Quando um Setor × Propriedade possuir responsável principal específico, esse usuário deve ficar hierarquicamente abaixo do responsável principal da propriedade e deve ser a referência direta dos usuários daquele setor.

### RN-ORG-193 — Setor sem responsável específico

Quando um Setor × Propriedade não possuir responsável principal específico, os usuários daquele setor devem ter como referência direta o responsável principal da propriedade.

### RN-ORG-194 — Responsáveis adicionais

Responsáveis adicionais não devem assumir automaticamente posição de chefia na árvore hierárquica. A posição de referência deve ser determinada pelo responsável principal.

### RN-ORG-195 — Cargo não determina hierarquia

O cargo ocupado pelo usuário não deve, isoladamente, estabelecer relações de superioridade ou subordinação.

### RN-ORG-196 — Precedência do responsável principal da propriedade

Quando o responsável principal de uma propriedade também estiver oficialmente vinculado a um setor dessa mesma propriedade, sua posição hierárquica deve permanecer no nível da propriedade, sem ficar subordinado ao responsável principal daquele setor.

### RN-ORG-197 — Prevenção de ciclos

O sistema deve impedir a formação de relações hierárquicas circulares. Para composição da cadeia hierárquica, a responsabilidade de nível mais abrangente deve prevalecer sobre a responsabilidade de nível inferior quando necessário para evitar ciclo.

## 21. Princípios de Acesso já Confirmados

As regras detalhadas de Perfis e Permissões serão tratadas em documento próprio. Para integração com Estrutura Organizacional, permanecem confirmados:

1. Cargo não concede permissão.
2. Perfil determina ações e visualizações permitidas.
3. Propriedade e setor podem participar da definição do escopo de dados e ações.
4. Determinadas permissões podem possuir alcance amplo ou global.
5. Um usuário pode possuir mais de um perfil de acesso.
6. Perfis não herdam automaticamente permissões entre si.
7. Estar vinculado à Sede não concede automaticamente acesso amplo.
8. O perfil Usuário Sede foi descartado.
9. Perfis identificados até o momento, como exemplos de perfis configuráveis: Administrador, Suporte, Recursos Humanos, Direção, Gestor, Coordenação e Usuário. Somente o perfil `admin` existe por padrão, conforme o ADR-007 e o ADR-013; os demais são criados conforme a necessidade, por decisão de Eduardo Kipper de 2026-10-06.

## 22. Pontos Fora do Escopo desta Especificação

### 22.1 Atuações eventuais ou extras

Atividades eventuais em outra propriedade ou setor não fazem parte do vínculo organizacional oficial e não criam vínculos adicionais no SURA.

### 22.2 Controle detalhado de arquivos

Classificação, listas específicas de acesso e demais regras de arquivos serão tratadas no bloco próprio de Controle de Arquivos.

### 22.3 Perfis e Permissões

A configuração efetiva das abrangências propriedades específicas, Todos os hotéis e Todas as propriedades, bem como as permissões associadas a cada perfil, será detalhada na especificação de Perfis e Permissões.

### 22.4 Auditoria técnica e segurança

Logs de consulta, autenticação, tentativas bloqueadas e outros eventos técnicos ou de segurança serão tratados de forma transversal, separados do histórico funcional deste documento.

## 23. O que ainda falta para concluir a Estrutura Organizacional

As regras anteriores representam decisões já confirmadas. Os itens abaixo ainda precisam de fechamento ou revisão antes de considerar a especificação finalizada para desenvolvimento.

### 23.1 Hierarquia — conclusão dos casos de uso

**Status:** parcialmente definido. Já estão confirmadas a formação pela responsabilidade principal, a relação propriedade → principal de setor → usuários, o fallback para o principal da propriedade, a independência do cargo e a prevenção de ciclos.

Ainda falta definir:

- como a árvore deve apresentar um responsável de setor/propriedade cujo vínculo oficial de trabalho esteja em outra propriedade ou setor;
- regras finais de Visualizar Subordinados de um Gestor;
- regras finais de Consultar Cadeia de Gestão;
- conteúdo e filtros de Visualizar Hierarquia Geral, por Propriedade, por Setor e por Cargo;
- regras funcionais de Exportar Organograma;
- validações adicionais do caso de uso Validar Hierarquia, além da prevenção de ciclos já confirmada.

### 23.2 Cadastros — campos e padrões ainda não fechados

Os campos obrigatórios, a situação na criação e o código interno da propriedade e do setor estão decididos na `RN-ORG-02`, na `RN-ORG-66` e nas `RN-ORG-198` a `RN-ORG-200`, por decisão de Eduardo Kipper de 2026-10-09, registrada na [TASK-DOC-042](../../09-tasks/documentacao/task-doc-042-conciliar-estrutura-organizacional-com-as-decisoes-do-mvp.md). O cargo já possui decisão de código automático, único e permanente (`RN-ORG-88`), nome e descrição opcional, sem setor (`RN-ORG-107`).

Ainda precisa ser confirmada, quando aplicável:

- eventual necessidade de descrições, classificações ou outros metadados de propriedade e setor.

### 23.3 Situações de status do usuário

A inativação e reativação já foram definidas. Ainda pode ser necessário fechar o efeito de outros estados de conta sobre responsabilidades já existentes, especialmente Bloqueado, caso o módulo de cadastro de usuários utilize esse status de forma operacional distinta de Inativo.

### 23.4 Revisão dos Casos de Uso originais após as decisões de negócio

Alguns casos de uso deverão ser revisados para refletir decisões tomadas durante a elaboração:

- Gerenciar Múltiplos Vínculos: o usuário não terá múltiplos vínculos oficiais ativos; terá um único vínculo oficial Propriedade + Setor + Cargo. Responsabilidades e abrangências são conceitos separados.
- Vincular Usuário ao Gestor / Alterar Gestor do Usuário: o gestor não será uma relação livre cadastrada manualmente; ele será derivado do responsável principal do Setor × Propriedade ou, na ausência deste, do responsável principal da propriedade.
- os casos de uso de Hierarquia deverão ser ajustados às regras finais quando o bloco for concluído.

### 23.5 Revisão editorial final

Após o fechamento das pendências, ainda será necessária uma rodada final para:

- revisar as regras, já renumeradas para `RN-ORG` e `RN-USER` conforme a seção 25;
- eliminar duplicidades e consolidar regras equivalentes;
- conferir referências cruzadas entre propriedade, setor, cargo, vínculo, responsabilidade e transferência;
- validar cobertura de todos os casos de uso da Estrutura Organizacional;
- padronizar terminologia e mensagens de bloqueio;
- produzir a versão final pronta para Desenvolvimento e QA.

## 24. Observações Finais

Este documento é uma consolidação das regras de negócio já validadas até 18/08/2026 e está adequado para apresentação e alinhamento gerencial, porém ainda não representa a versão final encerrada da especificação. A rastreabilidade formal entre regras de negócio e requisitos funcionais não deve ser incluída neste documento; ela será tratada no Documento de Requisitos Funcionais. As decisões registradas como confirmadas devem ser consideradas a referência atual de negócio para continuidade da especificação.

## 25. Correspondência de identificadores

As regras deste documento usavam o padrão `RB-GCA-<NN>`, com sufixos alfabéticos. A [TASK-DOC-026 — Unificar a taxonomia de identificadores](../../09-tasks/documentacao/task-doc-026-unificar-taxonomia-de-identificadores.md) converteu cada regra para o padrão `RN-<MODULO>-<NN>` do [Guia para agentes de IA](../../00-governanca/guia-para-agentes-de-ia.md#10-identificadores-e-rastreabilidade), atribuindo o módulo dono do dado conforme o [ADR-001 — Persistência por microsserviço](../../02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md). O conteúdo das regras não mudou.

- Siglas: `ORG` para Estrutura Organizacional e `USER` para Usuários. Nenhuma regra deste documento pertence a Arquivos;
- a numeração é sequencial por módulo, na ordem em que as regras aparecem neste documento, com no mínimo dois dígitos;
- os sufixos alfabéticos não têm equivalente no novo padrão: cada regra recebe número próprio;
- os identificadores antigos aparecem somente nesta tabela e não devem ser usados como referência vigente.

| Identificador antigo | Identificador novo | Módulo | Regra |
| --- | --- | --- | --- |
| `RB-GCA-070` | `RN-ORG-01` | Estrutura Organizacional | Conceito de propriedade |
| `RB-GCA-071` | `RN-ORG-02` | Estrutura Organizacional | Identificação da propriedade |
| `RB-GCA-072` | `RN-ORG-03` | Estrutura Organizacional | Status da propriedade |
| `RB-GCA-073` | `RN-ORG-04` | Estrutura Organizacional | Propriedade em implantação (descontinuada) |
| `RB-GCA-074` | `RN-ORG-05` | Estrutura Organizacional | Propriedade ativa |
| `RB-GCA-075` | `RN-ORG-06` | Estrutura Organizacional | Propriedade temporariamente suspensa |
| `RB-GCA-075-A` | `RN-ORG-07` | Estrutura Organizacional | Dados obrigatórios da suspensão |
| `RB-GCA-076` | `RN-ORG-08` | Estrutura Organizacional | Transições de status da propriedade |
| `RB-GCA-077` | `RN-ORG-09` | Estrutura Organizacional | Suspensão sem prazo |
| `RB-GCA-078` | `RN-ORG-10` | Estrutura Organizacional | Reativação da propriedade |
| `RB-GCA-079` | `RN-ORG-11` | Estrutura Organizacional | Exclusão em produção |
| `RB-GCA-079-A` | `RN-ORG-12` | Estrutura Organizacional | Exclusão em ambientes de teste |
| `RB-GCA-085` | `RN-ORG-13` | Estrutura Organizacional | Restrição por usuários ativos |
| `RB-GCA-085-A` | `RN-ORG-14` | Estrutura Organizacional | Suspensão não exige remoção de usuários |
| `RB-GCA-085-B` | `RN-ORG-15` | Estrutura Organizacional | Preservação do histórico dos usuários |
| `RB-GCA-085-C` | `RN-ORG-16` | Estrutura Organizacional | Convites pendentes |
| `RB-GCA-085-D` | `RN-ORG-17` | Estrutura Organizacional | Setores globais não são alterados |
| `RB-GCA-085-E` | `RN-ORG-18` | Estrutura Organizacional | Demais propriedades não são afetadas |
| `RB-GCA-085-F` | `RN-ORG-19` | Estrutura Organizacional | Encerramento automático Setor × Propriedade |
| `RB-GCA-085-G` | `RN-ORG-20` | Estrutura Organizacional | Histórico Setor × Propriedade |
| `RB-GCA-085-H` | `RN-ORG-21` | Estrutura Organizacional | Encerramento das responsabilidades |
| `RB-GCA-085-I` | `RN-ORG-22` | Estrutura Organizacional | Outras responsabilidades permanecem |
| `RB-GCA-085-J` | `RN-ORG-23` | Estrutura Organizacional | Histórico das responsabilidades |
| `RB-GCA-085-K` | `RN-ORG-24` | Estrutura Organizacional | Bloqueio de novos vínculos em propriedade inativa |
| `RB-GCA-085-L` | `RN-ORG-25` | Estrutura Organizacional | Indisponibilidade para seleção |
| `RB-GCA-085-M` | `RN-ORG-26` | Estrutura Organizacional | Consulta histórica |
| `RB-GCA-085-N` | `RN-ORG-27` | Estrutura Organizacional | Reativação não restaura vínculos |
| `RB-GCA-085-O` | `RN-ORG-28` | Estrutura Organizacional | Novos vínculos após reativação |
| `RB-GCA-085-P` | `RN-ORG-29` | Estrutura Organizacional | Convites não são reenviados |
| `RB-GCA-085-Q` | `RN-ORG-30` | Estrutura Organizacional | Histórico preservado após reativação |
| `RB-GCA-086` | `RN-ORG-31` | Estrutura Organizacional | Responsável obrigatório da propriedade |
| `RB-GCA-086-A` | `RN-ORG-32` | Estrutura Organizacional | Responsável na criação |
| `RB-GCA-086-B` | `RN-ORG-33` | Estrutura Organizacional | Múltiplos responsáveis por propriedade |
| `RB-GCA-086-C` | `RN-ORG-34` | Estrutura Organizacional | Responsável principal da propriedade |
| `RB-GCA-086-D` | `RN-ORG-35` | Estrutura Organizacional | Único responsável torna-se principal |
| `RB-GCA-086-E` | `RN-ORG-36` | Estrutura Organizacional | Responsáveis adicionais |
| `RB-GCA-086-F` | `RN-ORG-37` | Estrutura Organizacional | Alteração do principal |
| `RB-GCA-086-G` | `RN-ORG-38` | Estrutura Organizacional | Remoção do principal |
| `RB-GCA-086-H` | `RN-ORG-39` | Estrutura Organizacional | Último responsável |
| `RB-GCA-086-I` | `RN-ORG-40` | Estrutura Organizacional | Propriedade inativa |
| `RB-GCA-087` | `RN-ORG-41` | Estrutura Organizacional | Responsabilidade específica de Setor × Propriedade |
| `RB-GCA-087-A` | `RN-ORG-42` | Estrutura Organizacional | Múltiplos responsáveis específicos |
| `RB-GCA-087-B` | `RN-ORG-43` | Estrutura Organizacional | Principal do setor |
| `RB-GCA-087-C` | `RN-ORG-44` | Estrutura Organizacional | Único responsável específico torna-se principal |
| `RB-GCA-087-D` | `RN-ORG-45` | Estrutura Organizacional | Responsáveis adicionais do setor |
| `RB-GCA-087-E` | `RN-ORG-46` | Estrutura Organizacional | Ausência de responsável específico |
| `RB-GCA-087-F` | `RN-ORG-47` | Estrutura Organizacional | Alteração ou encerramento do principal do setor |
| `RB-GCA-087-G` | `RN-ORG-48` | Estrutura Organizacional | Retorno ao responsável da propriedade |
| `RB-GCA-087-H` | `RN-ORG-49` | Estrutura Organizacional | Escopo da responsabilidade do setor |
| `RB-GCA-088` | `RN-ORG-50` | Estrutura Organizacional | Usuário responsável por múltiplos setores |
| `RB-GCA-088-A` | `RN-ORG-51` | Estrutura Organizacional | Vínculo oficial diferente do escopo de responsabilidade |
| `RB-GCA-088-B` | `RN-ORG-52` | Estrutura Organizacional | Responsabilidade não cria estrutura |
| `RB-GCA-088-C` | `RN-ORG-53` | Estrutura Organizacional | Responsabilidade não concede permissão |
| `RB-GCA-088-D` | `RN-ORG-54` | Estrutura Organizacional | Histórico das responsabilidades |
| `RB-GCA-089` | `RN-ORG-55` | Estrutura Organizacional | Histórico Setor × Propriedade |
| `RB-GCA-089-A` | `RN-ORG-56` | Estrutura Organizacional | Usuários ativos impedem encerramento |
| `RB-GCA-089-B` | `RN-ORG-57` | Estrutura Organizacional | Tratamento dos usuários antes do encerramento |
| `RB-GCA-089-C` | `RN-ORG-58` | Estrutura Organizacional | Convites pendentes impedem encerramento |
| `RB-GCA-089-D` | `RN-ORG-59` | Estrutura Organizacional | Responsabilidades encerradas automaticamente |
| `RB-GCA-089-E` | `RN-ORG-60` | Estrutura Organizacional | Cadastro global do setor permanece |
| `RB-GCA-090` | `RN-ORG-61` | Estrutura Organizacional | Inativação global do setor |
| `RB-GCA-090-A` | `RN-ORG-62` | Estrutura Organizacional | Usuários devem ser tratados antes da inativação |
| `RB-GCA-090-B` | `RN-ORG-63` | Estrutura Organizacional | Convites pendentes devem ser cancelados |
| `RB-GCA-090-C` | `RN-ORG-64` | Estrutura Organizacional | Responsabilidades devem estar encerradas |
| `RB-GCA-090-D` | `RN-ORG-65` | Estrutura Organizacional | Histórico do setor |
| `RB-GCA-091` | `RN-ORG-66` | Estrutura Organizacional | Código interno do setor |
| `RB-GCA-091-A` | `RN-ORG-67` | Estrutura Organizacional | Nome único do setor |
| `RB-GCA-091-B` | `RN-ORG-68` | Estrutura Organizacional | Renomeação do setor |
| `RB-GCA-091-C` | `RN-ORG-69` | Estrutura Organizacional | Histórico da renomeação |
| `RB-GCA-091-D` | `RN-ORG-70` | Estrutura Organizacional | Reativação do setor |
| `RB-GCA-091-E` | `RN-ORG-71` | Estrutura Organizacional | Reativação não restaura vínculos |
| `RB-GCA-091-F` | `RN-ORG-72` | Estrutura Organizacional | Exclusão em produção |
| `RB-GCA-091-G` | `RN-ORG-73` | Estrutura Organizacional | Exclusão em teste |
| `RB-GCA-092` | `RN-ORG-74` | Estrutura Organizacional | Cargo pertence a setor |
| `RB-GCA-092-A` | `RN-ORG-75` | Estrutura Organizacional | Cargo não pode ser criado sem setor |
| `RB-GCA-092-B` | `RN-ORG-76` | Estrutura Organizacional | Compatibilidade usuário × setor × cargo |
| `RB-GCA-092-C` | `RN-ORG-77` | Estrutura Organizacional | Disponibilidade do cargo na propriedade |
| `RB-GCA-092-D` | `RN-ORG-78` | Estrutura Organizacional | Nome único do cargo |
| `RB-GCA-092-E` | `RN-ORG-79` | Estrutura Organizacional | Cargo pertence a um único setor |
| `RB-GCA-092-F` | `RN-ORG-80` | Estrutura Organizacional | Cargo compatível com o setor |
| `RB-GCA-092-G` | `RN-ORG-81` | Estrutura Organizacional | Duplicidade de nome |
| `RB-GCA-093` | `RN-ORG-82` | Estrutura Organizacional | Status do cargo |
| `RB-GCA-093-A` | `RN-ORG-83` | Estrutura Organizacional | Reativação do cargo |
| `RB-GCA-093-B` | `RN-ORG-84` | Estrutura Organizacional | Ocupantes ativos impedem inativação |
| `RB-GCA-093-C` | `RN-ORG-85` | Estrutura Organizacional | Tratamento dos ocupantes |
| `RB-GCA-093-D` | `RN-ORG-86` | Estrutura Organizacional | Histórico de ocupantes |
| `RB-GCA-093-E` | `RN-ORG-87` | Estrutura Organizacional | Reativação não restaura ocupantes |
| `RB-GCA-094` | `RN-ORG-88` | Estrutura Organizacional | Código interno do cargo |
| `RB-GCA-094-A` | `RN-ORG-89` | Estrutura Organizacional | Renomeação do cargo |
| `RB-GCA-094-B` | `RN-ORG-90` | Estrutura Organizacional | Histórico da renomeação |
| `RB-GCA-094-C` | `RN-ORG-91` | Estrutura Organizacional | Cargo não muda diretamente de setor |
| `RB-GCA-094-D` | `RN-ORG-92` | Estrutura Organizacional | Novo cargo em transferência de setor |
| `RB-GCA-094-E` | `RN-ORG-93` | Estrutura Organizacional | Histórico da transferência |
| `RB-GCA-094-F` | `RN-ORG-94` | Estrutura Organizacional | Inativação automática por setor |
| `RB-GCA-094-G` | `RN-ORG-95` | Estrutura Organizacional | Histórico da inativação automática |
| `RB-GCA-095` | `RN-ORG-96` | Estrutura Organizacional | Exclusão de cargo em produção |
| `RB-GCA-095-A` | `RN-ORG-97` | Estrutura Organizacional | Exclusão de cargo em teste |
| `RB-GCA-095-B` | `RN-ORG-98` | Estrutura Organizacional | Cargo inativo não pode ser usado |
| `RB-GCA-095-C` | `RN-ORG-99` | Estrutura Organizacional | Cargo inativo permanece no histórico |
| `RB-GCA-095-D` | `RN-ORG-100` | Estrutura Organizacional | Convites pendentes impedem inativação |
| `RB-GCA-095-D-A` | `RN-ORG-101` | Estrutura Organizacional | Tratamento dos convites |
| `RB-GCA-095-D-B` | `RN-ORG-102` | Estrutura Organizacional | Histórico do convite |
| `RB-GCA-095-E` | `RN-ORG-103` | Estrutura Organizacional | Renomeação com ocupantes ativos |
| `RB-GCA-095-F` | `RN-ORG-104` | Estrutura Organizacional | Renomeação não altera vínculo |
| `RB-GCA-096` | `RN-ORG-105` | Estrutura Organizacional | Cargo somente em setor ativo |
| `RB-GCA-096-A` | `RN-ORG-106` | Estrutura Organizacional | Status inicial |
| `RB-GCA-096-B` | `RN-ORG-107` | Estrutura Organizacional | Campos obrigatórios |
| `RB-GCA-096-C` | `RN-ORG-108` | Estrutura Organizacional | Descrição opcional |
| `RB-GCA-096-D` | `RN-ORG-109` | Estrutura Organizacional | Geração automática do código |
| `RB-GCA-096-E` | `RN-ORG-110` | Estrutura Organizacional | Código não reutilizável |
| `RB-GCA-097` | `RN-USER-01` | Usuários | Uma única propriedade oficial |
| `RB-GCA-097-A` | `RN-USER-02` | Usuários | Responsabilidade não cria vínculo de trabalho |
| `RB-GCA-097-B` | `RN-USER-03` | Usuários | Atuação eventual não altera propriedade oficial |
| `RB-GCA-097-C` | `RN-USER-04` | Usuários | Extras fora do vínculo organizacional |
| `RB-GCA-097-D` | `RN-USER-05` | Usuários | Propriedade oficial prevalece |
| `RB-GCA-097-E` | `RN-USER-06` | Usuários | Extra não altera setor ou cargo |
| `RB-GCA-098` | `RN-USER-07` | Usuários | Um único setor oficial |
| `RB-GCA-098-A` | `RN-USER-08` | Usuários | Atuação eventual em outro setor |
| `RB-GCA-098-B` | `RN-USER-09` | Usuários | Transferência encerra o setor anterior |
| `RB-GCA-099` | `RN-USER-10` | Usuários | Um único cargo oficial |
| `RB-GCA-099-A` | `RN-USER-11` | Usuários | Proibição de múltiplos vínculos oficiais |
| `RB-GCA-099-B` | `RN-USER-12` | Usuários | Vínculo completo obrigatório |
| `RB-GCA-099-C` | `RN-USER-13` | Usuários | Vínculo incompleto é inválido |
| `RB-GCA-099-D` | `RN-USER-14` | Usuários | Compatibilidade mínima |
| `RB-GCA-102` | `RN-USER-15` | Usuários | Alteração de cargo no mesmo setor |
| `RB-GCA-102-A` | `RN-USER-16` | Usuários | Propriedade e setor permanecem |
| `RB-GCA-102-B` | `RN-USER-17` | Usuários | Compatibilidade do novo cargo |
| `RB-GCA-102-C` | `RN-USER-18` | Usuários | Histórico do cargo anterior |
| `RB-GCA-102-D` | `RN-USER-19` | Usuários | Motivo e responsável |
| `RB-GCA-102-E` | `RN-USER-20` | Usuários | Apenas um cargo ativo |
| `RB-GCA-100` | `RN-USER-21` | Usuários | Transferência entre propriedades |
| `RB-GCA-100-A` | `RN-USER-22` | Usuários | Histórico do vínculo anterior |
| `RB-GCA-100-B` | `RN-USER-23` | Usuários | Setor obrigatório no destino |
| `RB-GCA-100-C` | `RN-USER-24` | Usuários | Cargo obrigatório no destino |
| `RB-GCA-100-D` | `RN-USER-25` | Usuários | Único vínculo ativo após conclusão |
| `RB-GCA-101` | `RN-USER-26` | Usuários | Transferência entre setores |
| `RB-GCA-101-A` | `RN-USER-27` | Usuários | Propriedade permanece a mesma |
| `RB-GCA-101-B` | `RN-USER-28` | Usuários | Histórico do vínculo anterior |
| `RB-GCA-101-C` | `RN-USER-29` | Usuários | Novo cargo obrigatório |
| `RB-GCA-101-D` | `RN-USER-30` | Usuários | Novo vínculo oficial |
| `RB-GCA-101-E` | `RN-USER-31` | Usuários | Origem envia a transferência |
| `RB-GCA-101-F` | `RN-USER-32` | Usuários | Aceite obrigatório do destino |
| `RB-GCA-101-G` | `RN-USER-33` | Usuários | Vínculo atual permanece enquanto pendente |
| `RB-GCA-101-H` | `RN-USER-34` | Usuários | Destino pode revisar o novo vínculo |
| `RB-GCA-101-I` | `RN-USER-35` | Usuários | Efetivação somente após aceite |
| `RB-GCA-101-J` | `RN-USER-36` | Usuários | Destino pode editar dados de destino |
| `RB-GCA-101-K` | `RN-USER-37` | Usuários | Destino pode alterar cargo sugerido |
| `RB-GCA-101-L` | `RN-USER-38` | Usuários | Restrição de edição |
| `RB-GCA-101-M` | `RN-USER-39` | Usuários | Aceite produz efeito organizacional |
| `RB-GCA-101-N` | `RN-USER-40` | Usuários | Rejeição pelo destino |
| `RB-GCA-101-O` | `RN-USER-41` | Usuários | Motivo obrigatório na rejeição |
| `RB-GCA-101-P` | `RN-USER-42` | Usuários | Rejeição preserva vínculo atual |
| `RB-GCA-101-Q` | `RN-USER-43` | Usuários | Rejeição retorna à origem |
| `RB-GCA-101-R` | `RN-USER-44` | Usuários | Histórico da rejeição |
| `RB-GCA-101-S` | `RN-USER-45` | Usuários | Reenvio após rejeição |
| `RB-GCA-101-T` | `RN-USER-46` | Usuários | Ajustes antes do reenvio |
| `RB-GCA-101-U` | `RN-USER-47` | Usuários | Histórico do reenvio |
| `RB-GCA-101-V` | `RN-USER-48` | Usuários | Novo aceite obrigatório |
| `RB-GCA-103` | `RN-USER-49` | Usuários | Solicitação da origem |
| `RB-GCA-103-A` | `RN-USER-50` | Usuários | Vínculo permanece ativo enquanto pendente |
| `RB-GCA-103-B` | `RN-USER-51` | Usuários | Destino revisa novo vínculo |
| `RB-GCA-103-C` | `RN-USER-52` | Usuários | Destino define setor e cargo válidos |
| `RB-GCA-103-D` | `RN-USER-53` | Usuários | Destino pode alterar proposta da origem |
| `RB-GCA-103-E` | `RN-USER-54` | Usuários | Aceite obrigatório |
| `RB-GCA-103-F` | `RN-USER-55` | Usuários | Encerramento do vínculo anterior |
| `RB-GCA-103-G` | `RN-USER-56` | Usuários | Rejeição pelo destino |
| `RB-GCA-103-H` | `RN-USER-57` | Usuários | Rejeição mantém vínculo atual |
| `RB-GCA-103-I` | `RN-USER-58` | Usuários | Reenvio |
| `RB-GCA-103-J` | `RN-USER-59` | Usuários | Histórico completo da transferência |
| `RB-GCA-103-K` | `RN-USER-60` | Usuários | Cancelamento pela origem antes do aceite |
| `RB-GCA-103-L` | `RN-USER-61` | Usuários | Motivo obrigatório no cancelamento da origem |
| `RB-GCA-103-M` | `RN-USER-62` | Usuários | Cancelamento não altera vínculo |
| `RB-GCA-103-N` | `RN-USER-63` | Usuários | Histórico do cancelamento |
| `RB-GCA-103-O` | `RN-USER-64` | Usuários | Tipo de efetivação |
| `RB-GCA-103-P` | `RN-USER-65` | Usuários | Transferência imediata |
| `RB-GCA-103-Q` | `RN-USER-66` | Usuários | Transferência agendada |
| `RB-GCA-103-R` | `RN-USER-67` | Usuários | Efetivação na data programada |
| `RB-GCA-103-S` | `RN-USER-68` | Usuários | Datas registradas |
| `RB-GCA-103-T` | `RN-USER-69` | Usuários | Revalidação antes da efetivação |
| `RB-GCA-103-U` | `RN-USER-70` | Usuários | Impedimentos na data programada |
| `RB-GCA-103-V` | `RN-USER-71` | Usuários | Vínculo atual permanece em caso de impedimento |
| `RB-GCA-103-W` | `RN-USER-72` | Usuários | Pendência para regularização |
| `RB-GCA-103-X` | `RN-USER-73` | Usuários | Cancelamento antes do aceite |
| `RB-GCA-103-Y` | `RN-USER-74` | Usuários | Cancelamento após aceite |
| `RB-GCA-103-Z` | `RN-USER-75` | Usuários | Motivo obrigatório após aceite |
| `RB-GCA-103-AA` | `RN-USER-76` | Usuários | Vínculo permanece inalterado |
| `RB-GCA-103-AB` | `RN-USER-77` | Usuários | Histórico de aceite e cancelamento |
| `RB-GCA-103-AC` | `RN-USER-78` | Usuários | Origem deve ser informada |
| `RB-GCA-103-AD` | `RN-USER-79` | Usuários | Transferência efetivada não é desfeita |
| `RB-GCA-103-AE` | `RN-USER-80` | Usuários | Retorno exige nova transferência |
| `RB-GCA-103-AF` | `RN-USER-81` | Usuários | Histórico de todas as movimentações |
| `RB-GCA-104` | `RN-USER-82` | Usuários | Inativação encerra o vínculo oficial |
| `RB-GCA-104-A` | `RN-USER-83` | Usuários | Histórico do vínculo encerrado |
| `RB-GCA-104-B` | `RN-USER-84` | Usuários | Usuário deixa de contar como ativo |
| `RB-GCA-104-C` | `RN-ORG-111` | Estrutura Organizacional | Responsabilidades do usuário inativado |
| `RB-GCA-104-D` | `RN-USER-85` | Usuários | Proteção do último responsável obrigatório |
| `RB-GCA-104-E` | `RN-USER-86` | Usuários | Reativação não restaura vínculo |
| `RB-GCA-104-F` | `RN-USER-87` | Usuários | Novo vínculo obrigatório na reativação |
| `RB-GCA-104-G` | `RN-ORG-112` | Estrutura Organizacional | Reativação não restaura responsabilidades |
| `RB-GCA-105` | `RN-ORG-113` | Estrutura Organizacional | Gestor derivado da estrutura |
| `RB-GCA-105-A` | `RN-ORG-114` | Estrutura Organizacional | Gestor pelo setor |
| `RB-GCA-105-B` | `RN-ORG-115` | Estrutura Organizacional | Gestor pela propriedade |
| `RB-GCA-105-C` | `RN-ORG-116` | Estrutura Organizacional | Responsáveis adicionais não substituem o gestor |
| `RB-GCA-105-D` | `RN-ORG-117` | Estrutura Organizacional | Alteração de principal altera a referência |
| `RB-GCA-105-E` | `RN-ORG-118` | Estrutura Organizacional | Transferência atualiza a referência do usuário |
| `RB-GCA-105-F` | `RN-ORG-119` | Estrutura Organizacional | Gestor não depende do cargo |
| `RB-GCA-106` | `RN-ORG-120` | Estrutura Organizacional | Modalidades de abrangência |
| `RB-GCA-106-A` | `RN-ORG-121` | Estrutura Organizacional | Propriedades específicas |
| `RB-GCA-106-B` | `RN-ORG-122` | Estrutura Organizacional | Escopo específico é fixo |
| `RB-GCA-106-C` | `RN-ORG-123` | Estrutura Organizacional | Todos os hotéis |
| `RB-GCA-106-D` | `RN-ORG-124` | Estrutura Organizacional | Todas as propriedades |
| `RB-GCA-106-E` | `RN-ORG-125` | Estrutura Organizacional | Escopos não são propriedades |
| `RB-GCA-106-F` | `RN-ORG-126` | Estrutura Organizacional | Modalidade única |
| `RB-GCA-106-G` | `RN-ORG-127` | Estrutura Organizacional | Alteração de abrangência |
| `RB-GCA-106-H` | `RN-ORG-128` | Estrutura Organizacional | Abrangência não cria responsabilidade |
| `RB-GCA-106-I` | `RN-ORG-129` | Estrutura Organizacional | Não exibição como responsável local |
| `RB-GCA-106-J` | `RN-ORG-130` | Estrutura Organizacional | Responsável principal preservado |
| `RB-GCA-107` | `RN-USER-88` | Usuários | Compatibilidade do vínculo organizacional |
| `RB-GCA-107-A` | `RN-USER-89` | Usuários | Status válido da propriedade |
| `RB-GCA-107-B` | `RN-USER-90` | Usuários | Propriedade inativa |
| `RB-GCA-107-C` | `RN-USER-91` | Usuários | Setor ativo |
| `RB-GCA-107-D` | `RN-USER-92` | Usuários | Setor × Propriedade ativo |
| `RB-GCA-107-E` | `RN-USER-93` | Usuários | Cargo ativo |
| `RB-GCA-107-F` | `RN-USER-94` | Usuários | Cargo pertence ao setor |
| `RB-GCA-107-G` | `RN-USER-95` | Usuários | Bloqueio da operação inválida |
| `RB-GCA-108` | `RN-ORG-131` | Estrutura Organizacional | Elegibilidade para nova responsabilidade |
| `RB-GCA-108-A` | `RN-ORG-132` | Estrutura Organizacional | Usuários não elegíveis |
| `RB-GCA-108-B` | `RN-ORG-133` | Estrutura Organizacional | Responsabilidade de setor exige estrutura válida |
| `RB-GCA-109` | `RN-ORG-134` | Estrutura Organizacional | Preservação da compatibilidade estrutural |
| `RB-GCA-109-A` | `RN-ORG-135` | Estrutura Organizacional | Validação prévia de impactos |
| `RB-GCA-109-B` | `RN-ORG-136` | Estrutura Organizacional | Usuários ativos bloqueiam alterações incompatíveis |
| `RB-GCA-109-C` | `RN-ORG-137` | Estrutura Organizacional | Processos pendentes bloqueiam alterações incompatíveis |
| `RB-GCA-109-D` | `RN-ORG-138` | Estrutura Organizacional | Regularização obrigatória |
| `RB-GCA-109-E` | `RN-ORG-139` | Estrutura Organizacional | Proibição de inconsistência automática |
| `RB-GCA-109-F` | `RN-ORG-140` | Estrutura Organizacional | Informação do impedimento |
| `RB-GCA-109-G` | `RN-ORG-141` | Estrutura Organizacional | Aplicação transversal |
| `RB-GCA-110` | `RN-USER-96` | Usuários | Identificação de vínculo inconsistente |
| `RB-GCA-110-A` | `RN-USER-97` | Usuários | Visibilidade da inconsistência |
| `RB-GCA-110-B` | `RN-USER-98` | Usuários | Não correção automática |
| `RB-GCA-110-C` | `RN-USER-99` | Usuários | Responsável pela regularização |
| `RB-GCA-110-D` | `RN-USER-100` | Usuários | Autocorreção quando o próprio usuário for responsável |
| `RB-GCA-110-E` | `RN-USER-101` | Usuários | Formas de regularização |
| `RB-GCA-110-F` | `RN-USER-102` | Usuários | Preservação histórica da correção |
| `RB-GCA-110-G` | `RN-USER-103` | Usuários | Encerramento da sinalização |
| `RB-GCA-110-H` | `RN-USER-104` | Usuários | Manutenção da conta ativa |
| `RB-GCA-110-I` | `RN-USER-105` | Usuários | Restrição das operações dependentes |
| `RB-GCA-110-J` | `RN-USER-106` | Usuários | Proibição de inferência automática |
| `RB-GCA-110-K` | `RN-USER-107` | Usuários | Acesso durante a inconsistência |
| `RB-GCA-111` | `RN-ORG-142` | Estrutura Organizacional | Independência entre vínculo e responsabilidade |
| `RB-GCA-111-A` | `RN-ORG-143` | Estrutura Organizacional | Validação independente |
| `RB-GCA-111-B` | `RN-ORG-144` | Estrutura Organizacional | Inconsistência da própria responsabilidade |
| `RB-GCA-111-C` | `RN-ORG-145` | Estrutura Organizacional | Inativação continua tendo efeito |
| `RB-GCA-112` | `RN-ORG-146` | Estrutura Organizacional | Rastreabilidade das alterações |
| `RB-GCA-112-A` | `RN-ORG-147` | Estrutura Organizacional | Identificação da operação |
| `RB-GCA-112-B` | `RN-ORG-148` | Estrutura Organizacional | Antes e depois |
| `RB-GCA-112-C` | `RN-ORG-149` | Estrutura Organizacional | Motivo |
| `RB-GCA-112-D` | `RN-ORG-150` | Estrutura Organizacional | Operações abrangidas |
| `RB-GCA-112-E` | `RN-ORG-151` | Estrutura Organizacional | Histórico imutável funcionalmente |
| `RB-GCA-112-F` | `RN-ORG-152` | Estrutura Organizacional | Encerramento em vez de sobrescrita |
| `RB-GCA-112-G` | `RN-ORG-153` | Estrutura Organizacional | Consultas comuns |
| `RB-GCA-112-H` | `RN-ORG-154` | Estrutura Organizacional | Separação de logs de segurança |
| `RB-GCA-112-I` | `RN-ORG-155` | Estrutura Organizacional | Operações bloqueadas |
| `RB-GCA-112-J` | `RN-ORG-156` | Estrutura Organizacional | Log técnico de bloqueios |
| `RB-GCA-112-K` | `RN-ORG-157` | Estrutura Organizacional | Retenção por tempo indeterminado |
| `RB-GCA-112-L` | `RN-ORG-158` | Estrutura Organizacional | Ausência de exclusão funcional |
| `RB-GCA-112-M` | `RN-ORG-159` | Estrutura Organizacional | Exclusão técnica excepcional |
| `RB-GCA-112-N` | `RN-ORG-160` | Estrutura Organizacional | Histórico permanente como regra de negócio |
| `RB-GCA-113` | `RN-ORG-161` | Estrutura Organizacional | Priorização da situação atual |
| `RB-GCA-113-A` | `RN-ORG-162` | Estrutura Organizacional | Histórico separado |
| `RB-GCA-113-B` | `RN-ORG-163` | Estrutura Organizacional | Consulta de propriedade |
| `RB-GCA-113-C` | `RN-ORG-164` | Estrutura Organizacional | Consulta de Setor × Propriedade |
| `RB-GCA-113-D` | `RN-ORG-165` | Estrutura Organizacional | Consulta de cargo |
| `RB-GCA-113-E` | `RN-ORG-166` | Estrutura Organizacional | Consulta de setor global |
| `RB-GCA-113-F` | `RN-ORG-167` | Estrutura Organizacional | Registros inativos nas listagens |
| `RB-GCA-113-G` | `RN-ORG-168` | Estrutura Organizacional | Filtro por situação |
| `RB-GCA-113-H` | `RN-ORG-169` | Estrutura Organizacional | Filtro de situação da listagem de propriedades |
| `RB-GCA-113-I` | `RN-ORG-170` | Estrutura Organizacional | Filtro de situação das listagens de setores e cargos |
| `RB-GCA-113-J` | `RN-ORG-171` | Estrutura Organizacional | Vínculos encerrados |
| `RB-GCA-114` | `RN-ORG-172` | Estrutura Organizacional | Relatórios organizacionais |
| `RB-GCA-114-A` | `RN-ORG-173` | Estrutura Organizacional | Usuários por propriedade |
| `RB-GCA-114-B` | `RN-ORG-174` | Estrutura Organizacional | Usuários por setor |
| `RB-GCA-114-C` | `RN-ORG-175` | Estrutura Organizacional | Usuários por cargo |
| `RB-GCA-114-D` | `RN-ORG-176` | Estrutura Organizacional | Setores por propriedade |
| `RB-GCA-114-E` | `RN-ORG-177` | Estrutura Organizacional | Responsáveis por propriedade |
| `RB-GCA-114-F` | `RN-ORG-178` | Estrutura Organizacional | Responsáveis por Setor × Propriedade |
| `RB-GCA-114-G` | `RN-ORG-179` | Estrutura Organizacional | Inconsistências organizacionais |
| `RB-GCA-114-H` | `RN-ORG-180` | Estrutura Organizacional | Filtros |
| `RB-GCA-114-I` | `RN-ORG-181` | Estrutura Organizacional | Situação atual por padrão |
| `RB-GCA-114-J` | `RN-ORG-182` | Estrutura Organizacional | Exportação |
| `RB-GCA-114-K` | `RN-ORG-183` | Estrutura Organizacional | Respeito às autorizações |
| `RB-GCA-114-L` | `RN-ORG-184` | Estrutura Organizacional | Consulta histórica por data |
| `RB-GCA-114-M` | `RN-ORG-185` | Estrutura Organizacional | Reconstrução temporal |
| `RB-GCA-114-N` | `RN-ORG-186` | Estrutura Organizacional | Elementos da fotografia histórica |
| `RB-GCA-114-O` | `RN-ORG-187` | Estrutura Organizacional | Separação da situação atual |
| `RB-GCA-114-P` | `RN-ORG-188` | Estrutura Organizacional | Exportação histórica |
| `RB-GCA-114-Q` | `RN-ORG-189` | Estrutura Organizacional | Nomenclatura histórica |
| `RB-GCA-115` | `RN-ORG-190` | Estrutura Organizacional | Formação da hierarquia |
| `RB-GCA-115-A` | `RN-ORG-191` | Estrutura Organizacional | Responsável principal da propriedade |
| `RB-GCA-115-B` | `RN-ORG-192` | Estrutura Organizacional | Responsável principal do setor |
| `RB-GCA-115-C` | `RN-ORG-193` | Estrutura Organizacional | Setor sem responsável específico |
| `RB-GCA-115-D` | `RN-ORG-194` | Estrutura Organizacional | Responsáveis adicionais |
| `RB-GCA-115-E` | `RN-ORG-195` | Estrutura Organizacional | Cargo não determina hierarquia |
| `RB-GCA-115-F` | `RN-ORG-196` | Estrutura Organizacional | Precedência do responsável principal da propriedade |
| `RB-GCA-115-G` | `RN-ORG-197` | Estrutura Organizacional | Prevenção de ciclos |

## Referências

- [Casos de uso de Estrutura Organizacional](casos-de-uso.md)
- [Matriz de permissões de Estrutura Organizacional](matriz-de-permissoes.md)
- [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml)
- [Módulo — Estrutura Organizacional](../../00-governanca/areas/modulo-estrutura-organizacional.md), com o índice completo do módulo

---

**Área:** [Produto](../../00-governanca/areas/area-produto.md) · **Módulo:** [Estrutura Organizacional](../../00-governanca/areas/modulo-estrutura-organizacional.md)
