---
tipo: adr
status: aprovado
identificador: ADR-008
decisao: aceito
area: arquitetura
atualizado_em: 2026-12-09
tags:
  - tipo/adr
  - status/aprovado
  - decisao/aceito
  - area/arquitetura
---

# ADR-008 — Retenção e integridade da auditoria

| Campo | Valor |
|---|---|
| Status | Aceito |
| Data | 2026-09-23 |
| Decisores | Tech Lead |
| Revisão | Revisão de 2026-12-09: categoria "Acesso excepcional a arquivos", conforme o [ADR-054 — Modelo de acesso às pastas de Arquivos](ADR-054-modelo-de-acesso-as-pastas-de-arquivos.md) |

## Contexto

O [HLD geral do SURA](../hld/hld-geral-sura.md) prevê logs estruturados num serviço de logs centralizado e arquivamento em armazenamento de objetos quando exigido pela política de retenção. A fonte legada exige retenção, controle de acesso, correlação e proteção contra alteração, sem definir prazos, categorias, mecanismo de imutabilidade, responsáveis ou processo de descarte. O HLD legado do módulo acrescenta preferência por política WORM quando exigida por conformidade.

Os eventos de autenticação contêm identificadores, endereço IP e outros dados pessoais. A solução precisa equilibrar investigação, auditoria, custo, minimização e obrigações legais.

## Decisão

### Categorias e prazos

| Categoria              | Conteúdo                                                            | Retenção |
| ---------------------- | ------------------------------------------------------------------- | -------- |
| Segurança              | Login, falha de autenticação, sessão, renovação, autorização negada | 5 anos   |
| Alterações de cadastro | Criação, edição, movimentação e inativação de registros             | 5 anos   |
| Acesso excepcional a arquivos | Acesso de emergência do `admin` às pastas (abertura, fim e cada arquivo acessado) e acesso individual a pasta ou arquivo (concessão, retirada e vencimento), conforme o [ADR-054](ADR-054-modelo-de-acesso-as-pastas-de-arquivos.md) | 5 anos |
| Log técnico            | Registro de aplicação e infraestrutura sem valor probatório         | 90 dias  |

Os cinco anos acompanham o prazo prescricional comum no Brasil e ficam sujeitos à validação jurídica e à política corporativa da Rede Andrade, que podem ajustá-lo.

Completado o prazo, os registros são eliminados, salvo preservação formal determinada por investigação em curso ou por obrigação legal. A preservação formal precisa ser registrada e ter responsável identificado.

### Destino e imutabilidade

| Período | Destino |
|---|---|
| Consulta operacional | Serviço de logs centralizado |
| Retenção longa | Armazenamento de objetos com retenção imutável (WORM) que nenhuma conta, nem a administrativa, remove antes do prazo |

O modo *compliance* é o que caracteriza WORM de fato: nele, nenhum principal — inclusive a conta raiz — pode apagar ou sobrescrever o objeto antes do término do prazo. Um bucket com apenas versionamento não oferece essa garantia, porque a exclusão definitiva continua possível para quem tiver permissão suficiente.

Os registros de log técnico permanecem somente no serviço de logs, pelos 90 dias, e não são arquivados.

### Acesso e dados pessoais

- A consulta à auditoria exige permissão específica, distinta das permissões de operação;
- toda consulta e toda exportação de auditoria geram, elas próprias, um evento de auditoria: quem vigia também fica registrado;
- senha, token bruto, código de recuperação e `resetToken` nunca são gravados, em nenhuma categoria;
- identificador de usuário e endereço IP são mantidos, por serem necessários à investigação, e são tratados como dado pessoal para efeito da LGPD;
- o evento registra usuário, ação, recurso, resultado, data e hora e identificador de correlação, conforme a [seção 7 do HLD geral do SURA](../hld/hld-geral-sura.md#7-segurança-e-lgpd).

Revisto em 2026-12-04, por decisão de Eduardo Kipper: a decisão passa a ser descrita pela capacidade, e não pelo produto de um provedor de nuvem, conforme o [ADR-044 — Provedor de nuvem em avaliação](ADR-044-provedor-de-nuvem-em-avaliacao.md).

## Consequências

- O SURA passa a precisar de uma rotina de exportação do serviço de logs para o armazenamento de objetos, com verificação de que o objeto foi gravado antes de a retenção curta expirar;
- A retenção imutável é irreversível: um objeto gravado com prazo de cinco anos não pode ser apagado nesse período, nem por engano, nem por pedido de titular. Isso é o efeito pretendido e precisa ser considerado antes de gravar;
- o direito de eliminação previsto na LGPD encontra, nesses registros, a exceção de cumprimento de obrigação legal e de exercício regular de direito. O tratamento de um pedido de titular deve ser avaliado caso a caso, e não por exclusão automática;
- auditar a própria consulta aumenta o volume de eventos, e é o que permite responder quem leu o histórico de uma pessoa;
- a permissão de auditoria entra no vocabulário de permissões do [ADR-007](ADR-007-modelo-de-autorizacao.md) e passa a ser resolvida como qualquer outra;
- custo de armazenamento cresce de forma previsível e proporcional ao volume de eventos de segurança e de cadastro, não ao de log técnico;
- a exportação de relatórios tratada no [ADR-018](ADR-018-exportacao-csv-direta-localizada.md) gera evento de auditoria por ser saída de dado em massa.

## Alternativas consideradas

Sobre prazos:

- **Tudo por 5 anos, inclusive log técnico:** rejeitado por acumular volume e dado pessoal sem necessidade, contra o princípio de minimização da LGPD;
- **Segurança 5 anos, cadastro 2 anos, técnico 30 dias:** preterido por deixar alteração de cadastro fora do alcance de disputa trabalhista mais antiga;
- **Segurança e cadastro 1 ano:** rejeitado por deixar o SURA sem evidência justamente no caso que mais costuma exigi-la.

Sobre destino e imutabilidade:

- **Serviço de logs com retenção longa, sem arquivamento:** rejeitado por custo por GB no longo prazo e por não oferecer imutabilidade contra quem tem permissão administrativa;
- **Tabela de auditoria no PostgreSQL com cópia em armazenamento de objetos:** rejeitado porque a trilha ficaria sujeita a `UPDATE` e `DELETE` de quem tivesse acesso ao banco;
- **Armazenamento de objetos apenas com versionamento:** rejeitado por permitir exclusão definitiva.

Sobre acesso:

- **Acesso somente pelo console do provedor de nuvem:** rejeitado por impedir qualquer apuração conduzida por RH ou suporte;
- **Acesso aberto a `admin` e `hr`:** rejeitado por ampliar demais o número de pessoas com acesso a dado pessoal de toda a rede;
- **Permissão própria sem auditar a consulta:** rejeitado por não responder quem leu o histórico de determinada pessoa.

## Critérios de revisão

Revisar o prazo de cinco anos quando houver validação jurídica ou definição de política corporativa da Rede Andrade. Revisar o desenho se o volume de eventos tornar o custo de arquivamento desproporcional, ou se surgir exigência de conformidade que peça mecanismo diferente de imutabilidade.

## Referências

- [HLD geral do SURA](../hld/hld-geral-sura.md), seções 7 e 9;
- [HLD do módulo de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/hld-do-modulo.md), seção 10;
- [Requisitos não funcionais de Autenticação e Acessos](../requisitos-nao-funcionais/autenticacao-e-acessos.md);
- [Regras de negócio de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/regras-de-negocio.md), `RN-AUTH-29`;
- [ADR-004 — Isolamento dos ambientes na nuvem](ADR-004-isolamento-dos-ambientes-na-nuvem.md);
- [ADR-007 — Modelo de autorização](ADR-007-modelo-de-autorizacao.md);
- [ADR-010 — camelCase nos contratos públicos](ADR-010-camel-case-contratos-publicos.md), quanto ao formato dos eventos;
- [ADR-018 — Exportação CSV direta e localizada](ADR-018-exportacao-csv-direta-localizada.md).

---

**Área:** [Arquitetura](../../00-governanca/areas/area-arquitetura.md)
