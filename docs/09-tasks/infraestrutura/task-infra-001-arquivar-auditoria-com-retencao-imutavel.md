---
tipo: task
status: aprovado
identificador: TASK-INFRA-001
area: infraestrutura
atualizado_em: 2026-12-04
tags:
  - tipo/task
  - status/aprovado
  - area/infraestrutura
---

# TASK-INFRA-001 — Arquivar a auditoria com retenção imutável

## Objetivo

Provisionar o arquivamento dos registros de auditoria em buckets com retenção imutável (WORM), e a rotina que os exporta do serviço de logs centralizado antes do vencimento da retenção curta.

## Contexto

Área de Infraestrutura. O [ADR-008](../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md) define retenção de 5 anos para eventos de segurança e de alterações de cadastro, 90 dias para log técnico, e exige imutabilidade real para o período longo.

O ponto de atenção desta task é irreversível: **a retenção imutável (WORM) não pode ser desfeita**. Um objeto gravado com prazo de cinco anos não pode ser apagado nesse período por nenhuma conta, nem a administrativa. Um erro de configuração de prazo ou de escopo não tem correção.

Esta task depende da [TASK-INFRA-004](task-infra-004-estruturar-a-infraestrutura-em-terraform.md), que estrutura o Terraform, e, por ela, da [TASK-INFRA-005](task-infra-005-contratar-o-provedor-de-nuvem-e-configurar-as-contas.md), que cria as contas.

## Escopo

- Buckets de auditoria por ambiente, conforme o [ADR-004](../../02-arquitetura/adrs/ADR-004-isolamento-dos-ambientes-na-nuvem.md);
- retenção imutável (WORM) de 5 anos no bucket de produção;
- retenção de 90 dias nos grupos de log técnico do serviço de logs centralizado;
- rotina de exportação dos eventos de segurança e de cadastro para o armazenamento de objetos, com verificação de gravação;
- bloqueio de acesso público, criptografia em repouso e política de acesso restrita.

## Fora do escopo

- Emissão dos eventos pela aplicação, tratada na [TASK-AUTH-021](../backend/task-auth-021-eventos-de-auditoria-e-consulta-protegida.md);
- consulta e exportação de auditoria pela API;
- processo de preservação formal por investigação, que é procedimento e não infraestrutura.

## Regras e referências

- [ADR-008 — Retenção e integridade da auditoria](../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md);
- [ADR-003 — Armazenamento de arquivos em buckets privados](../../02-arquitetura/adrs/ADR-003-armazenamento-de-arquivos-em-buckets-privados.md);
- [ADR-004 — Isolamento dos ambientes na nuvem](../../02-arquitetura/adrs/ADR-004-isolamento-dos-ambientes-na-nuvem.md);
- [HLD geral do SURA, seção 7](../../02-arquitetura/hld/hld-geral-sura.md#7-segurança-e-lgpd).

## Requisitos técnicos

- a retenção imutável é habilitada na criação do bucket, e não ativada depois;
- validar a configuração no ambiente de não produção, com prazo curto, antes de criar o bucket de produção com 5 anos;
- a rotina de exportação precisa confirmar a gravação do objeto antes que o registro expire no serviço de logs centralizado;
- a infraestrutura deve ser reproduzível por código, conforme o ADR-004;
- nenhuma função de aplicação recebe permissão de exclusão sobre o bucket de auditoria.

## Critérios de aceite

- [ ] Existe um bucket de auditoria por ambiente, com acesso público bloqueado e criptografia em repouso.
- [ ] O bucket de produção tem retenção imutável (WORM) de 5 anos.
- [ ] Uma tentativa de excluir um objeto do bucket de produção dentro do prazo falha, inclusive com credencial administrativa.
- [ ] Os grupos de log técnico no serviço de logs centralizado têm retenção de 90 dias.
- [ ] A rotina de exportação grava no armazenamento de objetos e registra a confirmação da gravação.
- [ ] Uma falha da rotina gera alarme antes de o registro expirar no serviço de logs centralizado.
- [ ] O bucket de não produção foi validado com prazo curto antes da criação do de produção.

## Pendências

Nenhuma.
