---
tipo: adr
status: aprovado
identificador: ADR-053
decisao: aceito
modulo: arquivos
area: arquitetura
atualizado_em: 2026-12-09
tags:
  - tipo/adr
  - status/aprovado
  - decisao/aceito
  - modulo/arquivos
  - area/arquitetura
---

# ADR-053 — Validação de documento e de áudio no Serviço de Arquivos

| Campo | Valor |
| --- | --- |
| Status | Aceito |
| Data | 2026-12-09 |
| Decisores | Tech Lead |
| Decisão no Suricato | Cumpre a condição da `DEC-005` q1 (documento e áudio só com o antivírus obrigatório), na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes). A escolha de entregar com a varredura simulada no ambiente local é do Tech Lead, de 2026-12-09, no planejamento da SPEC-001 |

## Contexto

O [ADR-023 — Verificação de conteúdo e antimalware dos arquivos](ADR-023-verificacao-de-conteudo-e-antimalware.md) põe todo arquivo do SURA em quarentena, com conferência do conteúdo real, limites, antivírus e liberação só depois da aprovação, em modo *fail closed*. Para imagem, a etapa de conversão reescreve os bytes e destrói carga embutida. Para um tipo novo, o ADR-023 diz que a conversão "é substituída pela validação própria daquele tipo, definida quando ele existir".

Agora dois tipos novos chegam:

- a SPEC-001 — Envio e pré-visualização de arquivo (PR #191) aceita documentos PDF, DOCX, XLSX, PPTX, TXT e CSV, até 25 MB, na biblioteca de arquivos (FR-004);
- a SPEC-029 — Envio de arquivos no Chat (PR #166) aceita os mesmos documentos e o áudio gravado pelo aplicativo, até 25 MB e 5 minutos (FR-002 e FR-003).

A `DEC-005` (q1 a q3) fixou essa lista, os limites e a condição: documento e áudio só são liberados depois de revisar o ADR-023, ou de criar um ADR novo, com o antivírus obrigatório.

Hoje o Serviço de Arquivos aceita só imagem. Ele tem a porta de varredura e uma varredura simulada, que a configuração recusa fora dos ambientes `local` e `test`. Sem varredura configurada, nada é liberado. O antivírus real ainda não foi contratado (fornecedor e custo `PENDENTE`, TASK-INFRA-006).

A decisão é de mão única pelo [ADR-032 — Quem decide e como se aprova](ADR-032-quem-decide-e-como-se-aprova.md), porque toca em segurança.

## Decisão

1. **Antivírus obrigatório, sem exceção.** Documento e áudio seguem o ADR-023 inteiro: quarentena, conteúdo real, limites, antivírus, liberação e *fail closed* em 15 minutos. Nenhum documento ou áudio é liberado sem varredura. Este é o ADR que a `DEC-005` q1 pede.
2. **Varredura por ambiente.** Nos ambientes `local` e `test` vale a varredura simulada que já existe, e documento e áudio são implementados e homologados nela. Nos demais ambientes, o Serviço de Arquivos só aceita documento e áudio quando houver antivírus real configurado. Sem ele, `createFile` recusa esses tipos como tipo não aceito, em vez de deixá-los vencer na quarentena. Ligar o antivírus é configuração, sem mudar código. Como o aplicativo sabe quais tipos o ambiente aceita fica no `plan.md` da SPEC-001.
3. **Validação própria de cada tipo**, no lugar da conversão. O tipo vem dos bytes, nunca da extensão nem do `Content-Type` informado, e os dois precisam concordar com os bytes:

   | Tipo | Conferência pelos bytes | Recusado quando |
   | --- | --- | --- |
   | PDF | Começa com a assinatura `%PDF-` | Está criptografado ou tem ação JavaScript, ação de abrir programa ou arquivo embutido |
   | DOCX, XLSX e PPTX | Pacote do Office Open XML: ZIP com `[Content_Types].xml` e a parte principal do tipo declarado | Tem macro, está protegido por senha ou passa dos limites de descompactação (tamanho total e número de entradas) definidos no plano |
   | TXT e CSV | Texto UTF-8 válido, sem byte nulo | Não é UTF-8 válido |
   | Áudio | Só o formato que o aplicativo grava (`DEC-005` q1): AAC em contêiner MPEG-4 (`.m4a`), conferido pelo cabeçalho do contêiner | Tem outro formato, ou a duração lida do arquivo passa de 5 minutos (`DEC-005` q3) |

   O limite é de 25 MB por documento ou áudio (`DEC-005` q2). A imagem segue o teto de 10 MB do [ADR-015](ADR-015-fotos-pelo-servico-de-arquivos.md). ZIP avulso, executável e qualquer tipo fora da lista são recusados.
4. **Sem reescrita.** Documento e áudio são guardados como foram enviados. A proteção vem das recusas do item 3 e do antivírus. O que não passa segue a tabela "Destino do que não for aprovado" do ADR-023.

## Consequências

- A SPEC-001 e a SPEC-029 implementam documento e áudio sem esperar o antivírus. A produção espera só a contratação, que é configuração. A divisão da SPEC-001 por causa do antivírus perde o motivo (`DEC-065` q3).
- O cenário 1 das histórias 2 e 3 da SPEC-029 ("enquanto o ADR não tiver merge, a opção não está disponível") passa a depender do ambiente: depois do merge deste ADR, a opção existe onde há varredura.
- O Serviço de Arquivos passa a ler a estrutura de PDF, de pacote Office e de contêiner MPEG-4. As bibliotecas ficam no `plan.md` da SPEC-001, que também mede o tempo de varredura de 25 MB contra a janela de 15 minutos (critério de revisão do ADR-023).
- Sem reescrita, o risco residual do documento é maior que o da imagem e fica coberto pelo antivírus. Os metadados do documento (como autor) ficam guardados. No MVP, o documento só é visto na pré-visualização de PDF, sem download (SPEC-001, FR-018 e FR-019).
- Alguns arquivos legítimos são recusados: PDF com senha ou com formulário em JavaScript, e planilha com macro. Quem envia vê a recusa genérica, sem o motivo (SPEC-001, FR-012).
- Áudio enviado de fora do gravador do aplicativo é recusado. Aceitar áudio da galeria exige revisar este ADR.
- Para desfazer, tira-se documento e áudio da lista de tipos aceitos. Os arquivos já liberados continuam servidos.

## Alternativas consideradas

| Alternativa | Por que não |
| --- | --- |
| Revisar o texto do ADR-023 em vez de um ADR novo | O ADR-023 já torna o antivírus obrigatório para todo arquivo e prevê a validação por tipo. Faltava só defini-la |
| Liberar só imagem fora do ambiente `local`, sem antivírus, como o critério de revisão do ADR-023 permite | Altera o ADR-023 e só se justificaria se a homologação precisasse ser na nuvem ainda em dezembro. Preterida pelo Tech Lead em 2026-12-09 |
| Converter documento para PDF e reprocessar o áudio, como na imagem | Põe um conversor de escritório e de áudio no caminho da entrada, com custo de processamento. Além disso, o documento original tem valor para quem o recebe |
| Aceitar o tipo e deixá-lo vencer na quarentena onde não há antivírus | O arquivo seria removido em silêncio 15 minutos depois do envio, sem dizer a quem enviou por que não foi aceito |

## Referências

- [ADR-023 — Verificação de conteúdo e antimalware dos arquivos](ADR-023-verificacao-de-conteudo-e-antimalware.md);
- [ADR-015 — Fotos pelo Serviço de Arquivos](ADR-015-fotos-pelo-servico-de-arquivos.md);
- [ADR-003 — Armazenamento de arquivos em buckets privados](ADR-003-armazenamento-de-arquivos-em-buckets-privados.md);
- [ADR-044 — Provedor de nuvem em avaliação](ADR-044-provedor-de-nuvem-em-avaliacao.md);
- [Contrato OpenAPI de Arquivos](../../04-contratos/openapi/arquivos.openapi.yaml), `createFile` e `FileContentType`;
- `DEC-005` e `DEC-065`, na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes).
