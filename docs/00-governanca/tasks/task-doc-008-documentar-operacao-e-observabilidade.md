# TASK-DOC-008 — Documentar operação, entrega e observabilidade

## Objetivo

Preparar a documentação necessária para configurar, entregar, monitorar, recuperar e suportar o SURA nos ambientes previstos.

## Contexto

O HLD geral registra direcionamentos de ambientes, AWS, CI/CD, observabilidade, auditoria, disponibilidade e recuperação, além de decisões ainda pendentes. O repositório prevê áreas específicas para esses documentos, mas elas ainda não foram criadas.

## Dependências

- [HLD geral](../../02-arquitetura/hld/hld-geral-sura.md) e ADRs revisados conforme [TASK-DOC-003](task-doc-003-revisar-hld-e-registrar-adrs.md);
- requisitos não funcionais aprovados;
- definições confirmadas de ambientes, infraestrutura como código, CI/CD, segurança, retenção e continuidade;
- contratos e componentes priorizados para implantação.

## Escopo

- documentar ambientes e seus limites em `docs/08-operacao/ambientes/`;
- documentar CI/CD, promoção, verificações e rollback em `docs/08-operacao/ci-cd/` e `docs/08-operacao/deploy/`;
- documentar logs, métricas, alertas, painéis e auditoria em `docs/08-operacao/monitoramento/` e `docs/08-operacao/observabilidade/`;
- criar runbooks para incidentes e procedimentos operacionais confirmados em `docs/08-operacao/runbooks/`;
- registrar requisitos técnicos de infraestrutura em tasks específicas quando houver implementação associada;
- vincular decisões arquiteturais e requisitos não funcionais aplicáveis.

## Fora do escopo

- definir silenciosamente SLA, RTO, RPO, retenção, limiares de alerta ou dimensionamento;
- incluir segredos, credenciais ou dados pessoais nos documentos;
- apresentar infraestrutura planejada como disponível sem evidência;
- substituir código de infraestrutura ou configuração por instruções manuais extensas.

## Critérios de aceite

- [ ] Os ambientes conhecidos, suas finalidades e formas de promoção estão documentados.
- [ ] Entrega, verificação de saúde e rollback possuem procedimentos rastreáveis quando definidos.
- [ ] Logs, métricas, alertas e auditoria indicam fontes, destinos e responsabilidades confirmados.
- [ ] Runbooks possuem gatilho, pré-condições, passos, validação e forma de escalonamento quando essas informações estiverem definidas.
- [ ] Segredos e dados sensíveis não foram registrados na documentação.
- [ ] Decisões ainda não aprovadas estão marcadas como `PENDENTE` e vinculadas ao ADR ou requisito adequado.

## Pendências

> **PENDENTE:** aprovar SLA, RTO, RPO, políticas de retenção e critérios de escalonamento operacional.

> **PENDENTE:** confirmar ferramentas, responsáveis e procedimentos de CI/CD, monitoramento e resposta a incidentes.
