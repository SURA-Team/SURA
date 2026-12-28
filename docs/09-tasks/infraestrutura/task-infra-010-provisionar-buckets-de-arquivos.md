---
tipo: task
status: aprovado
identificador: TASK-INFRA-010
modulo: arquivos
area: infraestrutura
atualizado_em: 2026-12-04
tags:
  - tipo/task
  - status/aprovado
  - area/infraestrutura
  - modulo/arquivos
---

# TASK-INFRA-010 — Provisionar os buckets de arquivos por ambiente

## Objetivo

Provisionar, por código, os buckets do Serviço de Arquivos em cada ambiente, privados, criptografados e acessíveis apenas pelo serviço e por URL assinada.

## Contexto

Área de Infraestrutura, a serviço do módulo de Arquivos. O [ADR-003](../../02-arquitetura/adrs/ADR-003-armazenamento-de-arquivos-em-buckets-privados.md) decide buckets privados, separados por ambiente, com criptografia em repouso e acesso público bloqueado. A [seção 8.1 do HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md#81-organização-na-nuvem) prevê "buckets independentes por ambiente".

Nenhuma task provisiona esses buckets. A [TASK-INFRA-001](task-infra-001-arquivar-auditoria-com-retencao-imutavel.md) trata apenas dos buckets de auditoria. A [TASK-ARQ-001](../backend/task-arq-001-servico-de-arquivos-envio-e-ciclo-de-vida.md) precisa deles para ser implantada nos ambientes na nuvem, e a [TASK-INFRA-006](task-infra-006-definir-o-servico-de-varredura-antimalware.md) usa o bucket de não produção para o teste de varredura.

## Escopo

- Um bucket de arquivos por ambiente;
- bloqueio de acesso público, criptografia em repouso e política que restringe o acesso ao Serviço de Arquivos;
- configuração de CORS compatível com o envio direto pelo aplicativo por URL assinada ([ADR-015](../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md));
- versionamento e ciclo de vida conforme a categoria do arquivo, quando definidos.

## Fora do escopo

- Emissão das URLs assinadas e rotina de órfãos, tratadas na TASK-ARQ-001;
- buckets de auditoria, tratados na TASK-INFRA-001;
- serviço de varredura, tratado na TASK-INFRA-006.

## Regras e referências

- [ADR-003 — Armazenamento de arquivos em buckets privados](../../02-arquitetura/adrs/ADR-003-armazenamento-de-arquivos-em-buckets-privados.md);
- [ADR-015 — Fotos pelo Serviço de Arquivos](../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md);
- [ADR-004 — Isolamento dos ambientes na nuvem](../../02-arquitetura/adrs/ADR-004-isolamento-dos-ambientes-na-nuvem.md);
- [ADR-024 — Infraestrutura como código com Terraform](../../02-arquitetura/adrs/ADR-024-infraestrutura-como-codigo-com-terraform.md);
- [HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md), seções 6.2 e 8.1.

## Dependências

Bloqueada por:

- [TASK-INFRA-005 — Contratar o provedor de nuvem e configurar as contas do SURA](task-infra-005-contratar-o-provedor-de-nuvem-e-configurar-as-contas.md);
- [TASK-INFRA-004 — Estruturar a infraestrutura em Terraform](task-infra-004-estruturar-a-infraestrutura-em-terraform.md).

Desbloqueia:

- [TASK-ARQ-001 — Envio e ciclo de vida no Serviço de Arquivos](../backend/task-arq-001-servico-de-arquivos-envio-e-ciclo-de-vida.md), na implantação nos ambientes na nuvem;
- [TASK-INFRA-006 — Definir e contratar o serviço de varredura antimalware](task-infra-006-definir-o-servico-de-varredura-antimalware.md), no teste com o bucket de não produção.

## Requisitos técnicos

- O bucket de produção fica na conta de produção, e os de desenvolvimento e homologação ficam na conta de não produção, separados entre si;
- nenhuma credencial de um ambiente alcança o bucket de outro;
- o acesso de leitura e escrita pelo cliente ocorre apenas por URL assinada;
- a infraestrutura é reproduzível por código;
- com o versionamento ligado, as versões anteriores dos objetos expiram pelo ciclo de vida; a alternativa é manter o versionamento desligado. Sem isso, o HEIC substituído pelo JPEG convertido e o arquivo apagado pela rotina de órfãos continuam guardados como versões anteriores, contra o [ADR-015](../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md) e a LGPD. A remoção pelo Serviço de Arquivos não informa a versão do objeto e, com o versionamento ligado, só cria um marcador de remoção. Decisão do Tech Lead na revisão técnica da [TASK-ARQ-001](../backend/task-arq-001-servico-de-arquivos-envio-e-ciclo-de-vida.md).

## Critérios de aceite

- [ ] Existe um bucket de arquivos por ambiente, e o de produção está na conta de produção.
- [ ] Uma requisição sem assinatura a um objeto do bucket é recusada.
- [ ] A criptografia em repouso está ativa em todos os buckets.
- [ ] A credencial do Serviço de Arquivos de um ambiente não acessa o bucket de outro ambiente.
- [ ] Um envio pelo aplicativo com URL assinada de escrita é aceito pelo CORS configurado.
- [ ] Os buckets estão descritos em código e reproduzem o ambiente do zero.
- [ ] O versionamento está desligado ou, se ligado, o ciclo de vida expira as versões anteriores dos objetos.

## Pendências

> **PENDENTE:** definir a política de versionamento e de ciclo de vida por categoria de arquivo. O ADR-003 manda configurá-las "conforme a categoria do arquivo", e a seção 6.2 do HLD geral remete a retenção ao contrato do módulo, mas nenhuma categoria nem prazo foi definido. Também falta escolher entre desligar o versionamento ou ligá-lo com expiração das versões anteriores, e, nesse caso, o prazo da expiração.
