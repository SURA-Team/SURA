---
tipo: adr
status: aprovado
identificador: ADR-003
decisao: aceito
area: arquitetura
atualizado_em: 2026-12-04
tags:
  - tipo/adr
  - status/aprovado
  - decisao/aceito
  - area/arquitetura
---

# ADR-003 — Armazenamento de arquivos em buckets privados

| Campo     | Valor          |
| --------- | -------------- |
| Status    | Aceito       |
| Data      | 2026-09-21     |
| Decisores | Tech Lead |

## Contexto

O SURA possuirá um serviço de arquivos e será acessado pela internet. Os arquivos precisam de armazenamento durável, controle de acesso, criptografia e crescimento independente do banco relacional.

## Decisão

Armazenar o conteúdo dos arquivos em **buckets privados de um serviço gerenciado de armazenamento de objetos** e manter metadados, vínculos e permissões no banco do Serviço de Arquivos.

- Uploads e downloads utilizarão URLs assinadas com validade curta;
- O acesso público aos buckets será bloqueado;
- Haverá buckets separados por ambiente;
- Criptografia em repouso será obrigatória;
- Políticas de ciclo de vida e versionamento serão configuradas conforme a categoria do arquivo;
- O Serviço de Arquivos continuará responsável pela autorização.

Revisto em 2026-12-04, por decisão de Eduardo Kipper: a decisão passa a ser descrita pela capacidade, e não pelo produto de um provedor de nuvem, conforme o [ADR-044 — Provedor de nuvem em avaliação](ADR-044-provedor-de-nuvem-em-avaliacao.md).

## Consequências

### Positivas

- Alta durabilidade e escala sem administração de servidor de arquivos;
- Reduz tráfego e processamento nos microsserviços ao usar URLs assinadas;
- Facilita políticas de retenção, versionamento e auditoria;
- Mantém arquivos fora do PostgreSQL.

### Negativas e riscos

- Exige controle rigoroso da validade e do escopo das URLs assinadas;
- Metadados no banco e objetos no armazenamento podem ficar inconsistentes em falhas parciais;
- Custos de armazenamento, requisições e transferência devem ser monitorados;
- Verificação antimalware e classificação de conteúdo exigirão fluxo adicional.

## Alternativas consideradas

- **Arquivos no PostgreSQL:** rejeitado por aumentar tamanho, backup e carga do banco;
- **Servidor de arquivos em máquina virtual:** rejeitado por exigir manutenção, escala e alta disponibilidade próprias;
- **Bucket público:** rejeitado por segurança e LGPD.

## Critérios de revisão

Reavaliar quando forem definidos tipos, volumes, retenções ou exigências legais que demandem classes de armazenamento ou controles adicionais.

## Referências

- [HLD geral do SURA](../hld/hld-geral-sura.md)
- [ADR-001 — Persistência por microsserviço](ADR-001-persistencia-por-microsservico.md)
- [ADR-004 — Isolamento dos ambientes na nuvem](ADR-004-isolamento-dos-ambientes-na-nuvem.md)

---

**Área:** [Arquitetura](../../00-governanca/areas/area-arquitetura.md)
