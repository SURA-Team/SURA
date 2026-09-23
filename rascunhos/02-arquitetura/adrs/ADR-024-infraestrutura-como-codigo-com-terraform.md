---
tipo: adr
status: rascunho
identificador: ADR-024
decisao: proposto
area: arquitetura
atualizado_em: 2026-09-23
aprovado_por:
aprovado_em:
tags:
  - tipo/adr
  - status/rascunho
  - decisao/proposto
  - area/arquitetura
---

# ADR-024 — Infraestrutura como código com Terraform

| Campo | Valor |
|---|---|
| Status | Proposto |
| Data | 2026-09-23 |
| Decisores | Eduardo Kipper |

## Contexto

O [ADR-004](../../../docs/02-arquitetura/adrs/ADR-004-isolamento-dos-ambientes-aws.md) exige que a infraestrutura seja reproduzível por código, e a [seção 12 do HLD geral do SURA](../../../docs/02-arquitetura/hld/hld-geral-sura.md#12-pendências-para-evolução) registra a definição da ferramenta como evolução pendente. Nenhum documento escolheu uma.

A pendência deixou de ser abstrata. Três tasks de infraestrutura dependem dela, e uma delas contém uma operação irreversível: a [TASK-INFRA-001](../../09-tasks/infraestrutura/task-infra-001-arquivar-auditoria-em-s3-com-object-lock.md) exige validar o Object Lock em não produção antes de criar o bucket de produção — o que só é confiável se o ambiente de validação for reproduzido com fidelidade.

## Decisão

### Ferramenta

Toda a infraestrutura da AWS é descrita em **Terraform**.

A escolha é deliberadamente independente da linguagem do backend: infraestrutura é descrita de forma declarativa, e o plano de mudança é revisado antes de ser aplicado. É o padrão mais difundido no mercado, o que facilita contratar, consultar e migrar conhecimento.

### Estado

O estado é remoto, em bucket S3 com bloqueio de concorrência, **um por conta**: o estado de produção vive na conta de produção, e o de não produção na conta de não produção, conforme o ADR-004.

O estado é tratado como ativo crítico: versionado, criptografado e com acesso restrito. Ele descreve a infraestrutura inteira e, em alguns recursos, contém valores sensíveis.

### Organização

Um conjunto de configuração por ambiente — desenvolvimento, homologação e produção —, com os mesmos módulos e valores distintos. A separação acompanha a do ADR-004 e impede que uma aplicação atinja o ambiente errado.

### Regras de uso

- Nenhum recurso de produção é criado ou alterado pelo console: o console é para leitura e diagnóstico;
- o plano é revisado antes de aplicar, e o que ele indicar destruir em produção exige confirmação explícita de pessoa responsável;
- recursos irreversíveis — como o Object Lock em modo *compliance* do [ADR-008](../../../docs/02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md) — são aplicados primeiro em não produção, com prazo curto, e só então em produção;
- o ambiente de desenvolvimento local do [ADR-022](../../../docs/02-arquitetura/adrs/ADR-022-ambiente-de-desenvolvimento-local.md) **não** é provisionado por Terraform: ele é composição de contêineres e não depende da AWS.

## Consequências

- Os ambientes passam a ser recriáveis, o que é pré-requisito para validar com segurança o que é irreversível;
- a revisão do plano antes de aplicar transforma mudança de infraestrutura em algo revisável como código, e não em ação de console sem rastro;
- o estado remoto vira dependência crítica: perdê-lo significa perder o vínculo entre a descrição e os recursos reais;
- há curva de aprendizado para quem não usa Terraform, e a equipe é pequena;
- a divergência entre o que está no código e o que existe de fato passa a ser um problema a monitorar, e não desaparece só por existir Terraform;
- o Object Lock criado por Terraform herda a irreversibilidade: um prazo errado aplicado por código é tão definitivo quanto um aplicado pelo console, o que torna a validação prévia em não produção obrigatória;
- descrever a infraestrutura de forma declarativa e independente da linguagem do backend significa que a equipe alterna entre dois modelos mentais, o que é o custo aceito em troca da difusão da ferramenta.

## Alternativas consideradas

- **AWS CDK em Python:** permitiria escrever infraestrutura na mesma linguagem do backend, com abstrações de alto nível e menos troca de contexto para a equipe. Preterida por amarrar o projeto mais fortemente à AWS e por gerar CloudFormation por baixo, o que acrescenta uma camada entre o que se escreve e o que se aplica;
- **CloudFormation direto:** nativo, sem ferramenta externa nem estado a gerenciar, e preterido pela verbosidade na escrita e na revisão;
- **Provisionamento manual documentado:** rejeitado por tornar impossível recriar o ambiente com fidelidade, o que inviabiliza a validação prévia exigida pela TASK-INFRA-001 e contraria o ADR-004;
- **Pulumi:** não avaliado em profundidade; resolveria o mesmo problema do CDK com menos acoplamento à AWS, e foi preterido pela adoção muito menor no mercado.

## Critérios de revisão

Reavaliar se a equipe crescer com perfis já familiarizados com CDK, ou se a manutenção do estado remoto mostrar-se um custo desproporcional ao tamanho da infraestrutura.

## Referências

- [ADR-004 — Isolamento dos ambientes AWS](../../../docs/02-arquitetura/adrs/ADR-004-isolamento-dos-ambientes-aws.md);
- [ADR-002 — Execução dos microsserviços no ECS com Fargate](../../../docs/02-arquitetura/adrs/ADR-002-execucao-dos-microsservicos-no-ecs-com-fargate.md);
- [ADR-008 — Retenção e integridade da auditoria](../../../docs/02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md);
- [ADR-009 — Redis para limite de requisições e cache](../../../docs/02-arquitetura/adrs/ADR-009-redis-para-limite-de-requisicoes-e-cache.md);
- [ADR-022 — Ambiente de desenvolvimento local](../../../docs/02-arquitetura/adrs/ADR-022-ambiente-de-desenvolvimento-local.md);
- [HLD geral do SURA](../../../docs/02-arquitetura/hld/hld-geral-sura.md), seções 8.1, 8.2 e 12;
- [Área — Infraestrutura](../../../docs/00-governanca/areas/area-infraestrutura.md).

---

**Área:** [Arquitetura](../../../docs/00-governanca/areas/area-arquitetura.md)
