# Requisitos não funcionais — Autenticação e Acessos

## Controle do documento

| Campo | Valor |
| --- | --- |
| Status | Em revisão |
| Data da revisão | 2026-09-21 |
| Fonte inicial | Documento legado `REQUISITOS - Módulo de Autenticação e Acesso.pdf` |
| Escopo | Qualidades e restrições técnicas específicas do módulo |

Os identificadores legados foram preservados. Regras funcionais duplicadas na fonte foram substituídas por referências aos documentos responsáveis.

## Segurança

### RNF-SEG-01 — Armazenamento seguro de senhas

As senhas devem ser armazenadas somente por meio de derivação criptográfica adequada para senhas, com parâmetros revisáveis e sem possibilidade de recuperação do valor original.

O algoritmo e os parâmetros dependem da aprovação do [ADR-006](../adrs/ADR-006-protecao-e-armazenamento-de-senhas.md). A indicação de `bcrypt` na fonte legada não é considerada decisão vigente até essa aprovação.

### RNF-SEG-02 — Proteção das credenciais em trânsito

Toda comunicação que transporte credenciais ou tokens deve utilizar HTTPS com TLS em versão aprovada pela política de segurança.

> **PENDENTE:** Segurança deve confirmar a versão mínima e os conjuntos criptográficos permitidos. A fonte legada indica TLS 1.2 ou superior.

### RNF-SEG-03 — Integridade e autenticidade dos tokens

Os tokens devem possuir proteção criptográfica que permita verificar integridade e autenticidade antes do uso.

Algoritmos, chaves, rotação e distribuição da verificação dependem do [ADR-005](../adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md).

### RNF-SEG-04 — Emissão condicionada de tokens

A emissão inicial de tokens deve ocorrer somente após autenticação bem-sucedida. Consulte `RF-A01`, `RF-A02` e `RF-A03` em [Requisitos funcionais](../../03-modulos/autenticacao-e-acessos/requisitos-funcionais.md).

### RNF-SEG-05 — Invalidação de sessão

O sistema deve impedir a renovação de uma sessão encerrada. Consulte `RF-A05` e `RN-AUTH-05` no módulo.

### RNF-SEG-06 — Controle de acesso

Operações protegidas devem aplicar o modelo de autorização aprovado e o princípio do menor privilégio. A decisão do modelo depende do [ADR-007](../adrs/ADR-007-modelo-de-autorizacao.md).

### RNF-SEG-07 — Bloqueio de usuários impedidos

Usuários cuja situação impeça autenticação não devem iniciar nem renovar sessões. Consulte `RN-AUTH-01` em [Regras de negócio](../../03-modulos/autenticacao-e-acessos/regras-de-negocio.md).

## Disponibilidade

### RNF-DISP-01 — Disponibilidade do serviço

> **PENDENTE:** definir a meta mensal de disponibilidade e sua forma de medição. A fonte legada propõe 99,5%, mas o [HLD geral](../hld/hld-geral-sura.md) declara que ainda não existe SLA formal aprovado.

### RNF-DISP-02 — Redundância do serviço

O serviço de autenticação em produção não deve depender de uma única instância de execução quando for classificado como serviço crítico.

> **PENDENTE:** confirmar a classificação de criticidade do serviço e as condições de degradação aceitáveis.

### RNF-DISP-03 — Disponibilidade da emissão e validação de tokens

A emissão e a validação de tokens devem permanecer disponíveis sob a carga aprovada para o módulo.

> **PENDENTE:** definir carga, duração, distribuição das operações e critérios objetivos para o teste.

## Desempenho e escalabilidade

### RNF-DESP-01 — Tempo de resposta do login

> **PENDENTE:** validar a proposta legada de até 2 segundos e definir percentil, ponto de medição, carga simultânea, ambiente e tratamento das dependências externas.

### RNF-DESP-02 — Tempo de validação de token

> **PENDENTE:** validar a proposta legada de até 500 milissegundos e definir percentil, ponto de medição, ambiente e carga.

### RNF-DESP-03 — Escalabilidade horizontal

O módulo deve permitir crescimento horizontal sem alteração estrutural para atender ao volume aprovado. O dimensionamento deve ser validado por teste de carga.

## Privacidade e LGPD

### RNF-LGPD-01 — Proteção de dados em logs

Logs e eventos de auditoria não devem armazenar senhas, tokens completos ou dados pessoais além do necessário para a finalidade do registro.

### RNF-LGPD-02 — Tratamento de dados pessoais

O tratamento de e-mail, identificadores, endereço IP e demais dados pessoais deve seguir as diretrizes de privacidade e retenção aprovadas para o SURA.

> **PENDENTE:** registrar a política aplicável e os prazos de retenção aprovados.

### RNF-LGPD-03 — Minimização dos tokens

Tokens devem conter somente informações necessárias à finalidade aprovada, conforme decisão do [ADR-005](../adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md).

## Auditoria e rastreabilidade

### RNF-AUD-01 — Retenção e armazenamento

Os registros devem permanecer disponíveis pelo período definido na política organizacional e protegidos durante todo o ciclo de vida.

> **PENDENTE:** definir períodos por categoria, destino de arquivamento e descarte no [ADR-008](../adrs/ADR-008-retencao-e-integridade-da-auditoria.md).

### RNF-AUD-02 — Rastreabilidade e correlação

Eventos devem permitir rastrear ações por usuário e origem e correlacionar a sequência entre serviços e requisições por identificador de correlação.

### RNF-AUD-03 — Integridade dos registros

Registros de auditoria devem ser protegidos contra alteração ou exclusão não autorizada.

> **PENDENTE:** selecionar os controles técnicos e o nível de imutabilidade no [ADR-008](../adrs/ADR-008-retencao-e-integridade-da-auditoria.md).

### RNF-AUD-04 — Acesso aos registros

O acesso aos registros deve seguir menor privilégio, e consultas ou exportações relevantes devem ser auditáveis.

> **PENDENTE:** definir perfis autorizados e quais operações administrativas exigem auditoria.

### RNF-AUD-05 — Sincronização de tempo

Os componentes que produzem eventos devem utilizar fonte de tempo sincronizada para manter consistência temporal.

### RNF-AUD-06 — Formato estruturado

Logs devem utilizar formato estruturado e campos padronizados. O conjunto inicial deve contemplar `timestamp`, tipo do evento, usuário quando aplicável, resultado, origem e identificador de correlação.

> **PENDENTE:** publicar o schema oficial dos eventos e as regras de versionamento antes da implementação dos contratos.
