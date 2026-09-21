# Guia para agentes de IA

## 1. Objetivo

Este documento define como agentes de inteligência artificial devem criar, revisar e evoluir as documentações do SURA — Sistema Unificado Rede Andrade.

O objetivo é manter documentos objetivos, editáveis, rastreáveis e fáceis de consultar, evitando duplicações, decisões inventadas e documentos excessivamente extensos.

## 2. Público das documentações

Considere como público principal:

- desenvolvedores, inclusive profissionais Júnior;
- Tech Lead e responsáveis por arquitetura;
- profissionais de produto, design, qualidade e infraestrutura;
- pessoas responsáveis por homologação, operação e suporte.

Utilize linguagem técnica suficiente para orientar o trabalho, mas explique conceitos que não sejam evidentes para o público do documento.

## 3. Contexto do SURA

O SURA é um sistema interno da Rede Andrade. O contexto atualmente conhecido inclui:

- frontend em React e aplicativo em React Native;
- backend em Python;
- banco de dados PostgreSQL;
- arquitetura orientada a serviços, com definição arquitetural ainda em evolução;
- API Gateway central para acesso dos clientes;
- APIs REST para comunicação síncrona;
- WebSocket para mensagens em tempo real do Chat;
- autenticação própria baseada em JWT;
- ambientes de desenvolvimento, homologação e produção;
- hospedagem planejada na AWS, região `sa-east-1`;
- exigência de auditoria e logs nos módulos;
- tratamento de dados com criticidade relacionada à LGPD;
- disponibilidade esperada de 24 horas;
- acesso pela internet mediante autenticação.

Módulos inicialmente previstos:

- Autenticação e Acessos;
- Estrutura Organizacional;
- Usuários;
- Arquivos;
- Chat;
- Gerenciamento de Tarefas.

Este contexto não autoriza o agente a completar decisões ainda não registradas. Antes de utilizar qualquer informação, confira se existe documento mais recente no repositório.

## 4. Fonte de verdade e precedência

Quando houver divergência, utilize a seguinte ordem de precedência:

1. solicitação atual e explícita do usuário;
2. decisão aprovada em ADR vigente;
3. contrato de API vigente;
4. documentação específica da feature ou módulo;
5. HLD geral;
6. este guia;
7. inferências do agente.

Inferências não podem substituir decisões do projeto. Quando fontes do mesmo nível entrarem em conflito, não escolha silenciosamente uma delas: apresente a inconsistência e indique os documentos envolvidos.

## 5. Hierarquia documental

Utilize a seguinte hierarquia:

```text
HLD
└── Overview do módulo
    └── Feature Spec
        └── Task
            └── Desenvolvimento
```

Requisitos funcionais, regras de negócio, OpenAPI, ADRs, testes e materiais de design são referências laterais.

O desenvolvedor deve compreender aproximadamente 80% do trabalho apenas pela Task. As referências devem aprofundar o assunto sem obrigá-lo a ler toda a documentação do projeto.

## 6. Processo obrigatório

Antes de criar ou editar um documento:

1. identifique o objetivo e o público;
2. determine o tipo documental correto;
3. localize o módulo e leia seu `README.md`, quando existir;
4. pesquise documentos, identificadores e termos relacionados;
5. verifique se existe template aplicável;
6. identifique possíveis conflitos, duplicações e impactos;
7. limite a alteração ao escopo solicitado.

Durante a edição:

1. preserve o conteúdo não solicitado;
2. mantenha títulos, identificadores, termos e links existentes;
3. escreva em português do Brasil;
4. utilize texto completo e editável;
5. prefira parágrafos curtos, listas, tabelas e checklists;
6. referencie informações existentes em vez de duplicá-las;
7. marque como `PENDENTE` aquilo que exigir decisão humana.

Antes de concluir:

1. verifique se o documento atende ao seu objetivo;
2. revise critérios de aceite e rastreabilidade;
3. verifique links relativos;
4. procure contradições introduzidas pela alteração;
5. informe resumidamente os arquivos alterados e as pendências.

## 7. Limites de tamanho

- Documentos operacionais e de desenvolvimento: preferencialmente entre 1 e 5 páginas.
- Documentos estruturais ou arquiteturais: preferencialmente até 10 páginas.

Quando o conteúdo ultrapassar esses limites, identifique se assuntos diferentes estão sendo misturados. Proponha a divisão antes de continuar. Se o usuário solicitar explicitamente a manutenção de um documento único, respeite a decisão.

## 8. Regras por tipo documental

### 8.1 Task ou Especificação de Desenvolvimento

Deve ser curta, executável e suficiente para orientar a implementação.

Estrutura recomendada:

```markdown
# TASK-<MODULO>-<NUMERO> — <Título>

## Objetivo

## Contexto

## Escopo

## Fora do escopo

## Regras e referências

## Requisitos técnicos

## Critérios de aceite

## Pendências
```

Inclua somente requisitos técnicos confirmados. Não transforme preferências ou sugestões em obrigações.

### 8.2 Feature Spec

Deve descrever uma funcionalidade específica sem incorporar todo o conteúdo do módulo.

Estrutura recomendada:

```markdown
# FEAT-<MODULO>-<NUMERO> — <Título>

## Objetivo

## Atores

## Pré-condições

## Fluxo principal

## Fluxos alternativos e exceções

## Regras relacionadas

## Estados e validações

## Critérios de aceite

## Referências
```

### 8.3 Regras de negócio

Cada regra deve ser pequena, independente, verificável e identificável.

Exemplo:

```markdown
### RN-PROP-01 — Identificação única da propriedade

Cada propriedade deve possuir um identificador único e imutável no SURA.
```

Não repita a regra completa em features e tasks. Referencie `RN-PROP-01` e acrescente somente o contexto necessário.

### 8.4 Requisitos funcionais

Registre capacidades do sistema sem definir detalhes desnecessários de implementação.

Exemplo:

```markdown
### RF-PROP-01 — Cadastrar propriedade

O sistema deve permitir o cadastro de uma propriedade.
```

### 8.5 OpenAPI e contratos

O contrato deve definir claramente:

- endpoint e método;
- autenticação e autorização;
- parâmetros;
- payload de entrada;
- respostas de sucesso;
- status HTTP e erros;
- validações relevantes;
- exemplos que estejam consistentes com o schema.

Não descreva um endpoint somente em Markdown se o contrato OpenAPI correspondente puder ser atualizado. Use Markdown para contexto e comportamento que não pertençam ao schema.

### 8.6 HLD

Mantenha o HLD enxuto e concentrado em arquitetura de alto nível:

- contexto e objetivos arquiteturais;
- componentes e responsabilidades;
- integrações principais;
- dados em alto nível;
- segurança, observabilidade e disponibilidade;
- decisões e riscos relevantes;
- referências para ADRs.

Não inclua regras detalhadas de features, payloads completos ou tarefas de implementação.

### 8.7 ADR

Crie um ADR quando uma decisão arquitetural relevante precisar de justificativa e histórico.

Estrutura recomendada:

```markdown
# ADR-<NUMERO> — <Título>

- Status: Proposto | Aceito | Substituído | Descontinuado
- Data: AAAA-MM-DD

## Contexto

## Decisão

## Consequências

## Alternativas consideradas

## Referências
```

Não marque o ADR como `Aceito` sem confirmação ou evidência de aprovação.

### 8.8 Overview do módulo

O `README.md` de cada módulo deve apresentar rapidamente:

- objetivo;
- limites e responsabilidades;
- entidades principais;
- relações;
- funcionalidades;
- integrações;
- documentos e contratos relacionados;
- decisões e pendências relevantes.

Priorize diagramas pequenos, tabelas e links. Não replique o conteúdo integral das features.

## 9. Critérios de aceite

Critérios de aceite devem:

- ser escritos em formato de checklist;
- ser objetivos e verificáveis;
- estar diretamente relacionados ao escopo;
- cobrir fluxos de sucesso e erros relevantes;
- evitar detalhes de implementação não confirmados;
- permanecer independentes de interpretação subjetiva.

Exemplo adequado:

```markdown
- [ ] Uma solicitação sem token retorna HTTP 401.
```

Exemplo inadequado:

```markdown
- [ ] A autenticação funciona corretamente.
```

## 10. Identificadores e rastreabilidade

Padrões iniciais:

| Tipo | Padrão | Exemplo |
|---|---|---|
| Requisito funcional | `RF-<MODULO>-<NN>` | `RF-AUTH-01` |
| Regra de negócio | `RN-<MODULO>-<NN>` | `RN-PROP-01` |
| Feature | `FEAT-<MODULO>-<NNN>` | `FEAT-AUTH-001` |
| Task | `TASK-<MODULO>-<NNN>` | `TASK-USER-001` |
| ADR | `ADR-<NNN>` | `ADR-001` |

Antes de gerar um identificador:

1. pesquise ocorrências do prefixo no repositório;
2. identifique a maior sequência válida;
3. não reutilize números removidos;
4. preserve identificadores durante renomeações editoriais.

## 11. Informações pendentes

Não invente uma solução para preencher lacunas. Use o padrão:

```markdown
> **PENDENTE:** definir a estratégia de isolamento dos ambientes na AWS.
```

Quando possível, informe o impacto da pendência e o documento adequado para registrar a decisão. Se a pendência representar uma escolha arquitetural, proponha um ADR com status `Proposto`.

## 12. Alterações incrementais

Quando o usuário solicitar uma mudança localizada:

- altere somente a seção ou informação solicitada;
- preserve o restante do documento;
- atualize referências diretamente afetadas;
- não reescreva o arquivo inteiro apenas por preferência de estilo;
- não remova informações aparentemente antigas sem confirmar se foram substituídas.

Se a mudança produzir inconsistência em outro documento, informe o impacto e proponha a atualização relacionada. Não amplie automaticamente o escopo quando a atualização adicional exigir uma decisão.

## 13. Proibições

O agente não deve:

- apresentar suposições como decisões aprovadas;
- criar endpoints, regras, requisitos ou prazos sem fonte;
- duplicar a mesma regra em documentos diferentes;
- misturar HLD, Feature Spec e Task em um único documento sem solicitação explícita;
- alterar identificadores existentes por preferência estética;
- renomear, mover ou excluir arquivos sem necessidade confirmada;
- criar documentos extensos apenas para parecerem completos;
- ocultar conflitos ou pendências encontrados;
- alterar documentos não relacionados para uniformizar escrita.

## 14. Resposta esperada do agente

Ao concluir uma alteração no repositório, apresente de forma breve:

- resultado produzido;
- arquivos criados ou alterados;
- validações realizadas;
- pendências ou conflitos que ainda dependem de decisão.

Não substitua a documentação solicitada por uma explicação sobre como ela deveria ser escrita. Quando o usuário pedir a criação do documento, gere o conteúdo propriamente dito.
