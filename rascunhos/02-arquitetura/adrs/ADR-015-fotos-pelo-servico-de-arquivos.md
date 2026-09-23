---
tipo: adr
status: rascunho
identificador: ADR-015
decisao: proposto
modulo: estrutura-organizacional
area: arquitetura
atualizado_em: 2026-09-23
aprovado_por:
aprovado_em:
tags:
  - tipo/adr
  - status/rascunho
  - decisao/proposto
  - modulo/estrutura-organizacional
  - area/arquitetura
---

# ADR-015 — Fotos pelo Serviço de Arquivos

| Campo | Valor |
|---|---|
| Status | Proposto |
| Data | 2026-09-23 |
| Decisores | Eduardo Kipper |

## Contexto

O mock do aplicativo mantém a URI local da foto da propriedade, que não pode ser usada por outro dispositivo. Enviar a imagem junto do cadastro acoplaria Estrutura Organizacional ao armazenamento binário, contra a separação de responsabilidades do [ADR-001](../../../docs/02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md).

O [ADR-003](../../../docs/02-arquitetura/adrs/ADR-003-armazenamento-de-arquivos-no-amazon-s3.md) já definiu buckets privados no S3 com URLs assinadas, e atribuiu ao Serviço de Arquivos a autorização e os metadados.

## Decisão

### Vínculo no contrato

A foto é enviada ao Serviço de Arquivos. O contrato de propriedade recebe e armazena `photoFileId`; `photoUrl` é resolvida pelo backend para leitura e é somente leitura.

### Fluxo de envio em duas etapas

1. Uma chamada ao Serviço de Arquivos cria o registro do arquivo e devolve uma URL assinada de escrita e o `fileId`;
2. o aplicativo envia o binário direto ao S3, usando a URL assinada;
3. o `fileId` é informado no cadastro ou na edição da propriedade.

O binário não passa pelos contêineres dos serviços, o que preserva a economia de banda e de processamento que motivou as URLs assinadas.

### Arquivos órfãos

Um arquivo nasce sem vínculo. Uma rotina diária remove os que permanecerem sem vínculo por mais de 24 horas. A responsabilidade é do Serviço de Arquivos.

### Tipos, tamanho e validade

| Item | Valor |
|---|---|
| Tipos aceitos no envio | JPEG, PNG, WebP e HEIC |
| Tamanho máximo | 10 MB |
| Validade da URL assinada de leitura | 15 minutos |

**HEIC é convertido para JPEG na entrada**, e apenas o arquivo convertido é armazenado. O formato padrão do iPhone não é exibido por navegadores nem pelo Android; converter na ingestão faz o envio funcionar sem que o usuário precise saber disso, e toda leitura passa a funcionar em qualquer plataforma. O original não é preservado, porque aqui ele não tem valor próprio.

### Resiliência

A chamada de Estrutura Organizacional ao Serviço de Arquivos, para resolver `photoUrl`, obedece à [seção 5.4 do HLD geral do SURA](../../../docs/02-arquitetura/hld/hld-geral-sura.md#54-comunicação-entre-serviços): timeout obrigatório, retentativa apenas por ser operação de leitura idempotente, e circuit breaker. A indisponibilidade do Serviço de Arquivos não impede listar ou consultar propriedades: a foto deixa de ser resolvida, e o restante do recurso é devolvido.

## Consequências

- Centraliza segurança, armazenamento e ciclo de vida dos arquivos em um único serviço, reutilizável pelos demais módulos;
- mantém as requisições de propriedade em JSON, sem multipart;
- o cadastro passa a depender de um envio anterior: a foto precisa existir antes de a propriedade ser salva;
- a conversão de HEIC coloca processamento de imagem no caminho da ingestão, e o Serviço de Arquivos passa a precisar de uma biblioteca de conversão;
- o teto de 10 MB aceita foto de celular recente sem exigir redimensionamento no aplicativo, ao custo de armazenamento maior;
- a URL de 15 minutos é suficiente para carregar uma listagem e curta para reuso indevido, mas obriga o aplicativo a não guardar a URL em cache além desse prazo;
- a rotina de limpeza precisa distinguir arquivo órfão de arquivo recém-enviado e ainda não vinculado, o que a janela de 24 horas resolve;
- o módulo Arquivos ainda não possui documentação em `docs/03-modulos/`, e Estrutura Organizacional não possui Overview nem HLD. Registrar o efeito desta decisão nesses documentos é entrega própria, dependente de eles existirem.

## Alternativas consideradas

Sobre o vínculo:

- **Multipart no cadastro da propriedade:** rejeitada pelo acoplamento entre domínio e armazenamento binário;
- **Endpoint de foto dentro do recurso propriedade:** rejeitada por duplicar responsabilidade do Serviço de Arquivos.

Sobre o fluxo:

- **Upload direto ao Serviço de Arquivos, em multipart:** mais simples para o cliente, rejeitada por fazer todo o tráfego de binário passar pelos contêineres;
- **Vínculo declarado no próprio envio, sem estado órfão:** rejeitada porque obriga a propriedade a existir antes da foto, o que quebra o cadastro em que a foto é escolhida antes de salvar;
- **Limpeza manual dos órfãos:** rejeitada por acumular silenciosamente arquivos com dado pessoal, contra as diretrizes de LGPD do HLD geral.

Sobre tipos e validade:

- **JPEG e PNG, 2 MB, URL de 5 minutos:** preterida por recusar foto de celular recente sem redimensionamento no aplicativo;
- **Qualquer imagem, 20 MB, URL de 24 horas:** rejeitada por ampliar custo, risco de conteúdo inesperado e tempo de exposição do link.

Sobre HEIC:

- **Guardar o original e gerar derivadas:** preterida por multiplicar objetos por foto sem necessidade, já que o original não tem valor próprio aqui;
- **Converter sob demanda na leitura:** rejeitada por colocar processamento de imagem no caminho de cada visualização, contra a ideia de servir direto do S3;
- **Exigir que o aplicativo converta antes de enviar:** rejeitada por replicar a responsabilidade em cada cliente, incluindo o futuro desktop.

## Critérios de revisão

Reavaliar o teto de 10 MB e a validade de 15 minutos quando houver medição de uso real. Reavaliar a conversão de HEIC se surgir necessidade de preservar o arquivo original.

## Referências

- [ADR-003 — Armazenamento de arquivos no Amazon S3](../../../docs/02-arquitetura/adrs/ADR-003-armazenamento-de-arquivos-no-amazon-s3.md);
- [ADR-001 — Persistência por microsserviço](../../../docs/02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md);
- [ADR-008 — Retenção e integridade da auditoria](../../../docs/02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md);
- [HLD geral do SURA](../../../docs/02-arquitetura/hld/hld-geral-sura.md), seções 5.4 e 6.2;
- [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml), esquemas `Property` e `PropertyInput`;
- [ADR-016 — Mutações de colaboradores no Serviço de Usuários](ADR-016-mutacoes-colaboradores-servico-usuarios.md).

---

**Área:** [Arquitetura](../../../docs/00-governanca/areas/area-arquitetura.md) · **Módulo:** [Estrutura Organizacional](../../../docs/00-governanca/areas/modulo-estrutura-organizacional.md)
