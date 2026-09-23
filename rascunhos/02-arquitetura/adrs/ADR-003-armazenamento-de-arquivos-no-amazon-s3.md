---
tipo: adr
status: em-revisao
identificador: ADR-003
decisao: proposto
area: arquitetura
atualizado_em: 2026-09-21
aprovado_por:
aprovado_em:
tags:
  - tipo/adr
  - status/em-revisao
  - decisao/proposto
  - area/arquitetura
---

# ADR-003 — Armazenamento de arquivos no Amazon S3

| Campo | Valor |
|---|---|
| Status | Proposto |
| Data | 2026-09-21 |
| Decisores | PENDENTE — proposto: Tech Lead, segurança e responsáveis pelos módulos consumidores |

## Contexto

O SURA possuirá um serviço de arquivos e será acessado pela internet. Os arquivos precisam de armazenamento durável, controle de acesso, criptografia e crescimento independente do banco relacional.

## Decisão

Armazenar o conteúdo dos arquivos em **buckets privados do Amazon S3** e manter metadados, vínculos e permissões no banco do Serviço de Arquivos.

- Uploads e downloads utilizarão URLs assinadas com validade curta;
- O acesso público aos buckets será bloqueado;
- Haverá buckets separados por ambiente;
- Criptografia em repouso será obrigatória;
- Políticas de ciclo de vida e versionamento serão configuradas conforme a categoria do arquivo;
- O Serviço de Arquivos continuará responsável pela autorização.

## Consequências

### Positivas

- Alta durabilidade e escala sem administração de servidor de arquivos;
- Reduz tráfego e processamento nos microsserviços ao usar URLs assinadas;
- Facilita políticas de retenção, versionamento e auditoria;
- Mantém arquivos fora do PostgreSQL.

### Negativas e riscos

- Exige controle rigoroso da validade e do escopo das URLs assinadas;
- Metadados no banco e objetos no S3 podem ficar inconsistentes em falhas parciais;
- Custos de armazenamento, requisições e transferência devem ser monitorados;
- Verificação antimalware e classificação de conteúdo exigirão fluxo adicional.

## Alternativas consideradas

- **Arquivos no PostgreSQL:** rejeitado por aumentar tamanho, backup e carga do banco;
- **Servidor de arquivos em EC2:** rejeitado por exigir manutenção, escala e alta disponibilidade próprias;
- **Bucket público:** rejeitado por segurança e LGPD.

## Critérios de revisão

Reavaliar quando forem definidos tipos, volumes, retenções ou exigências legais que demandem classes de armazenamento ou controles adicionais.

## Referências

- [HLD geral do SURA](../../../docs/02-arquitetura/hld/hld-geral-sura.md)
- [ADR-001 — Persistência por microsserviço](../../../docs/02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md)
- [ADR-004 — Isolamento dos ambientes AWS](ADR-004-isolamento-dos-ambientes-aws.md)

---

**Área:** [Arquitetura](../../../docs/00-governanca/areas/area-arquitetura.md)
