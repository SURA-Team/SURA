---
tipo: adr
status: aprovado
identificador: ADR-015
decisao: aceito
modulo:
  - estrutura-organizacional
  - arquivos
area: arquitetura
atualizado_em: 2026-12-09
tags:
  - tipo/adr
  - status/aprovado
  - decisao/aceito
  - modulo/estrutura-organizacional
  - modulo/arquivos
  - area/arquitetura
---

# ADR-015 — Fotos pelo Serviço de Arquivos

| Campo | Valor |
|---|---|
| Status | Aceito |
| Data | 2026-09-23 |
| Decisores | Tech Lead |
| Revisão | Revisão de 2026-12-09: a foto da propriedade ganha a finalidade própria `propertyPhoto`, e o arquivo da biblioteca (`general`) liberado sai da rotina de órfãos, por decisão do Tech Lead no planejamento da SPEC-001 — Envio e pré-visualização de arquivo (D1 do `plan.md`, PR #191) |

## Contexto

O mock do aplicativo mantém a URI local da foto da propriedade, que não pode ser usada por outro dispositivo. Enviar a imagem junto do cadastro acoplaria Estrutura Organizacional ao armazenamento binário, contra a separação de responsabilidades do [ADR-001](ADR-001-persistencia-por-microsservico.md).

O [ADR-003](ADR-003-armazenamento-de-arquivos-em-buckets-privados.md) já definiu buckets privados com URLs assinadas, e atribuiu ao Serviço de Arquivos a autorização e os metadados.

## Decisão

### Vínculo no contrato

A foto é enviada ao Serviço de Arquivos. O contrato de propriedade recebe e armazena `photoFileId`; `photoUrl` é resolvida pelo backend para leitura e é somente leitura.

### Fluxo de envio em duas etapas

1. Uma chamada ao Serviço de Arquivos cria o registro do arquivo e devolve uma URL assinada de escrita e o `fileId`;
2. o aplicativo envia o binário direto ao armazenamento de objetos, usando a URL assinada;
3. o `fileId` é informado no cadastro ou na edição da propriedade.

O binário não passa pelos contêineres dos serviços, o que preserva a economia de banda e de processamento que motivou as URLs assinadas.

### Arquivos órfãos

Um arquivo nasce sem vínculo. Uma rotina diária remove os que permanecerem sem vínculo por mais de 24 horas. A responsabilidade é do Serviço de Arquivos.

**Revisão de 2026-12-09.** A rotina vale para os arquivos que existem para ser vinculados a um recurso: a foto da propriedade, a foto de perfil e o anexo do Chat. O arquivo da biblioteca (finalidade `general`) nunca é vinculado a um recurso: ele fica numa pasta ou em "Arquivos fora de pastas" ([ADR-054 — Modelo de acesso às pastas de Arquivos](ADR-054-modelo-de-acesso-as-pastas-de-arquivos.md), item 6). Por isso:

- o arquivo da biblioteca liberado não é removido pela rotina;
- da biblioteca, a rotina remove só o registro cujo conteúdo nunca chegou: o que continua em quarentena, sem verificação pedida, mais de 24 horas depois da criação;
- a foto da propriedade deixa de usar a finalidade `general` e passa a ter finalidade própria, `propertyPhoto`, com os tipos e o tamanho da tabela abaixo. O aplicativo envia `propertyPhoto` no cadastro e na edição da propriedade;
- uma migração troca para `propertyPhoto` a finalidade dos arquivos `general` com vínculo de propriedade. Como o provedor de nuvem ainda está em avaliação ([ADR-044 — Provedor de nuvem em avaliação](ADR-044-provedor-de-nuvem-em-avaliacao.md)), ela alcança só os ambientes de desenvolvimento.

### Tipos, tamanho e validade

| Item | Valor |
|---|---|
| Tipos aceitos no envio | JPEG, PNG, WebP e HEIC |
| Tamanho máximo | 10 MB |
| Validade da URL assinada de leitura | 15 minutos |

**HEIC é convertido para JPEG na entrada**, e apenas o arquivo convertido é armazenado. O formato padrão do iPhone não é exibido por navegadores nem pelo Android; converter na ingestão faz o envio funcionar sem que o usuário precise saber disso, e toda leitura passa a funcionar em qualquer plataforma. O original não é preservado, porque aqui ele não tem valor próprio.

### Resiliência

A chamada de Estrutura Organizacional ao Serviço de Arquivos, para resolver `photoUrl`, obedece à [seção 5.4 do HLD geral do SURA](../hld/hld-geral-sura.md#54-comunicação-entre-serviços): timeout obrigatório, retentativa apenas por ser operação de leitura idempotente, e circuit breaker. A indisponibilidade do Serviço de Arquivos não impede listar ou consultar propriedades: a foto deixa de ser resolvida, e o restante do recurso é devolvido.

## Consequências

- Centraliza segurança, armazenamento e ciclo de vida dos arquivos em um único serviço, reutilizável pelos demais módulos;
- mantém as requisições de propriedade em JSON, sem multipart;
- o cadastro passa a depender de um envio anterior: a foto precisa existir antes de a propriedade ser salva;
- a conversão de HEIC coloca processamento de imagem no caminho da ingestão, e o Serviço de Arquivos passa a precisar de uma biblioteca de conversão;
- o teto de 10 MB aceita foto de celular recente sem exigir redimensionamento no aplicativo, ao custo de armazenamento maior;
- a URL de 15 minutos é suficiente para carregar uma listagem e curta para reuso indevido, mas obriga o aplicativo a não guardar a URL em cache além desse prazo;
- a rotina de limpeza precisa distinguir arquivo órfão de arquivo recém-enviado e ainda não vinculado, o que a janela de 24 horas resolve;
- desde a revisão de 2026-12-09, o arquivo da biblioteca fica guardado até ser removido por alguém, e o armazenamento cresce com o uso. Para desfazer a revisão, a finalidade `propertyPhoto` fica sem uso, uma migração inversa a troca de volta por `general`, e a rotina volta a valer para todos os arquivos;
- o módulo Arquivos ainda não possui documentação em `docs/03-modulos/`, e Estrutura Organizacional não possui Overview nem HLD. Registrar o efeito desta decisão nesses documentos é entrega própria, dependente de eles existirem.

## Alternativas consideradas

Sobre o vínculo:

- **Multipart no cadastro da propriedade:** rejeitada pelo acoplamento entre domínio e armazenamento binário;
- **Endpoint de foto dentro do recurso propriedade:** rejeitada por duplicar responsabilidade do Serviço de Arquivos.

Sobre o fluxo:

- **Upload direto ao Serviço de Arquivos, em multipart:** mais simples para o cliente, rejeitada por fazer todo o tráfego de binário passar pelos contêineres;
- **Vínculo declarado no próprio envio, sem estado órfão:** rejeitada porque obriga a propriedade a existir antes da foto, o que quebra o cadastro em que a foto é escolhida antes de salvar;
- **Limpeza manual dos órfãos:** rejeitada por acumular silenciosamente arquivos com dado pessoal, contra as diretrizes de LGPD do HLD geral.

Sobre a biblioteca fora da rotina de órfãos (revisão de 2026-12-09):

- **Vincular o arquivo da biblioteca a um recurso fictício:** rejeitada por esconder a regra;
- **Manter a foto da propriedade em `general` e exigir nome também nela:** rejeitada porque não resolve os órfãos nem os tipos por finalidade, e a foto da propriedade aceitaria documento;
- **Esperar a pasta da SPEC-002 servir de vínculo:** rejeitada porque a biblioteca perderia os arquivos até lá, e o arquivo sem pasta, em "Arquivos fora de pastas", continuaria sendo removido.

Sobre tipos e validade:

- **JPEG e PNG, 2 MB, URL de 5 minutos:** preterida por recusar foto de celular recente sem redimensionamento no aplicativo;
- **Qualquer imagem, 20 MB, URL de 24 horas:** rejeitada por ampliar custo, risco de conteúdo inesperado e tempo de exposição do link.

Sobre HEIC:

- **Guardar o original e gerar derivadas:** preterida por multiplicar objetos por foto sem necessidade, já que o original não tem valor próprio aqui;
- **Converter sob demanda na leitura:** rejeitada por colocar processamento de imagem no caminho de cada visualização, contra a ideia de servir direto do armazenamento de objetos;
- **Exigir que o aplicativo converta antes de enviar:** rejeitada por replicar a responsabilidade em cada cliente, incluindo o futuro desktop.

## Critérios de revisão

Reavaliar o teto de 10 MB e a validade de 15 minutos quando houver medição de uso real. Reavaliar a conversão de HEIC se surgir necessidade de preservar o arquivo original.

## Referências

- [ADR-003 — Armazenamento de arquivos em buckets privados](ADR-003-armazenamento-de-arquivos-em-buckets-privados.md);
- [ADR-054 — Modelo de acesso às pastas de Arquivos](ADR-054-modelo-de-acesso-as-pastas-de-arquivos.md);
- [ADR-001 — Persistência por microsserviço](ADR-001-persistencia-por-microsservico.md);
- [ADR-008 — Retenção e integridade da auditoria](ADR-008-retencao-e-integridade-da-auditoria.md);
- [HLD geral do SURA](../hld/hld-geral-sura.md), seções 5.4 e 6.2;
- [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml), esquemas `Property` e `PropertyInput`;
- [ADR-016 — Mutações de colaboradores no Serviço de Usuários](ADR-016-mutacoes-colaboradores-servico-usuarios.md).

---

**Área:** [Arquitetura](../../00-governanca/areas/area-arquitetura.md) · **Módulo:** [Estrutura Organizacional](../../00-governanca/areas/modulo-estrutura-organizacional.md)
