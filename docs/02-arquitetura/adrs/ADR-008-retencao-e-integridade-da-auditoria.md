# ADR-008 — Retenção e integridade da auditoria

- Status: Proposto
- Data: 2026-09-21
- Decisores: Segurança, responsáveis por Privacidade, Tech Lead e Infraestrutura

## Contexto

O HLD prevê logs estruturados no Amazon CloudWatch Logs e arquivamento no Amazon S3 quando exigido pela política de retenção. O documento legado requer retenção, controle de acesso, correlação e proteção contra alteração, mas não define prazos, categorias, mecanismo de imutabilidade, responsáveis ou processo de descarte.

Os eventos de autenticação podem conter identificadores, endereço IP e outros dados pessoais. A solução deve equilibrar investigação, auditoria, custo, minimização e obrigações legais.

## Decisão

> **PENDENTE:** aprovar:
>
> - categorias de eventos e respectivos prazos de retenção;
> - destino de consulta operacional e de arquivamento;
> - nível de imutabilidade exigido e mecanismo técnico aplicável;
> - criptografia, chaves e segregação de acesso;
> - perfis autorizados a consultar ou exportar e auditoria dessas operações;
> - processo de expiração, descarte, preservação por investigação e atendimento a titulares;
> - schema mínimo, versionamento e tratamento de dados pessoais;
> - objetivos de disponibilidade e recuperação dos registros.

Até a aprovação, nenhuma duração ou tecnologia de imutabilidade deve ser tratada como política vigente.

## Consequências

- Retenção maior amplia capacidade de investigação e também custo, exposição e obrigações de privacidade;
- Imutabilidade forte protege evidências, mas restringe correções e exclusões e exige processo de exceção compatível com obrigações legais;
- Separar consulta operacional de arquivo reduz custo de longo prazo e aumenta a complexidade de recuperação;
- Padronização e correlação permitem reconstruir eventos entre serviços;
- Acesso administrativo aos registros passa a exigir governança e auditoria próprias.

## Alternativas consideradas

- **CloudWatch Logs com retenção por grupo:** favorece consulta operacional e integração com a plataforma, com retenção e acesso configurados por categoria;
- **Arquivamento em S3 com controles de imutabilidade:** favorece retenção prolongada e proteção adicional, exigindo desenho de ciclo de vida e recuperação;
- **Plataforma dedicada de SIEM:** amplia correlação, alertas e investigação, com custo e operação adicionais;
- **Retenção única para todos os eventos:** operação simples, mas inadequada quando categorias possuem finalidades, riscos e obrigações diferentes;
- **Retenção por categoria:** reduz excesso de dados e exige classificação e governança consistentes.

## Critérios para decisão

- requisitos legais, de privacidade e de auditoria aprovados;
- cenários de investigação e tempo necessário para consulta;
- volume estimado e custo de armazenamento e recuperação;
- segregação de funções e capacidade operacional;
- requisitos de integridade probatória e de exclusão de dados.

## Referências

- [HLD geral do SURA](../hld/hld-geral-sura.md)
- [Requisitos não funcionais de Autenticação e Acessos](../requisitos-nao-funcionais/autenticacao-e-acessos.md)
- [Regras de negócio de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/regras-de-negocio.md)
- [ADR-004 — Isolamento dos ambientes AWS](ADR-004-isolamento-dos-ambientes-aws.md)
