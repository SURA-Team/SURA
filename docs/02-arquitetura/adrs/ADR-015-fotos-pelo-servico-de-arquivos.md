# ADR-015 — Fotos pelo Serviço de Arquivos

| Campo | Valor |
|---|---|
| Status | Proposto |
| Data | 22/09/2026 |
| Decisores | Tech Lead, backend e frontend |

## Contexto

O mock mantém URI local da foto, que não pode ser usada por outros dispositivos. Enviar a imagem junto do cadastro também acoplaria Estrutura Organizacional ao armazenamento binário.

## Decisão

A foto será enviada ao Serviço de Arquivos. O contrato de propriedade receberá e armazenará `photoFileId`; `photoUrl` será resolvida pelo backend para leitura.

### Itens ainda não decididos

> **PENDENTE:** aprovar a decisão proposta acima.

> **PENDENTE:** definir as rotas, os tipos permitidos, o tamanho máximo e o ciclo de vida do Serviço de Arquivos, incluindo a limpeza de arquivos enviados e não vinculados e seu responsável.

> **PENDENTE:** definir como `photoUrl` é resolvida, a validade da URL assinada prevista na seção 6.2 do [HLD geral](../hld/hld-geral-sura.md) e os timeouts, as retentativas e o circuit breaker da chamada entre Estrutura Organizacional e Arquivos, exigidos pela seção 5.4 do mesmo documento.

> **PENDENTE:** o módulo Arquivos ainda não possui documentação em `docs/03-modulos/`, e Estrutura Organizacional possui regras, casos de uso e matriz de permissões, mas não Overview nem HLD. Registrar ali o efeito desta decisão antes de elaborar as Tasks.

## Consequências

### Positivas

- Centraliza segurança, armazenamento e ciclo de vida dos arquivos;
- mantém requisições de propriedades em JSON;
- permite reutilizar a política de arquivos em outros módulos.

### Negativas e riscos

- Cadastro passa a depender de upload anterior;
- exige limpeza de arquivos enviados e não vinculados;
- as rotas do Serviço de Arquivos ainda precisam ser definidas.

## Alternativas consideradas

- **Multipart no cadastro:** rejeitada pelo acoplamento entre domínio e arquivo;
- **Endpoint de foto na propriedade:** rejeitada por duplicar responsabilidade do Serviço de Arquivos.

## Referências

- [ADR-003 — Armazenamento de arquivos no Amazon S3](ADR-003-armazenamento-de-arquivos-no-amazon-s3.md);
- [HLD geral do SURA](../hld/hld-geral-sura.md), seções 5.4 e 6.2;
- [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml), esquemas `Property` e `PropertyInput` (contrato de API do SURA 1.0.0, seções 6.1 e 6.6).
