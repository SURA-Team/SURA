# Autenticação e Acessos

## Objetivo

O módulo de Autenticação e Acessos valida a identidade dos usuários, mantém o ciclo de vida das sessões e fornece as informações necessárias para que os demais módulos autorizem operações protegidas.

Este Overview reorganiza o conteúdo do documento legado `REQUISITOS - Módulo de Autenticação e Acesso.pdf`, complementado pelo documento legado `Protótipo de Alto Nível` (versão 1.0 de 05/03/2026), cuja arquitetura está no [HLD do módulo](hld-do-modulo.md). O conteúdo importado permanece **em revisão** até que as pendências registradas sejam validadas.

## Limites e responsabilidades

### Responsabilidades do módulo

- autenticar usuários por e-mail e senha;
- emitir, renovar e invalidar tokens de acesso e de renovação;
- encerrar sessões e estendê-las mediante confirmação explícita de atividade;
- iniciar e concluir a redefinição de senha e permitir a alteração de senha pelo usuário autenticado;
- aplicar o controle de acesso definido para perfis e permissões;
- bloquear temporariamente tentativas de autenticação conforme a regra vigente;
- produzir eventos de auditoria relacionados a autenticação, sessão, senha e acesso negado.

### Fora dos limites do módulo

- manter os dados cadastrais e a situação funcional do usuário, responsabilidade do módulo de Usuários;
- definir cargos, hierarquias e vínculos organizacionais;
- manter a política corporativa de retenção de logs;
- definir propriedades visuais, navegação e mensagens das interfaces;
- substituir a autorização específica que cada serviço deve executar sobre suas próprias operações.

## Conceitos principais

| Conceito | Uso no módulo | Fonte ou pendência |
| --- | --- | --- |
| Usuário | Identidade cuja credencial e situação são verificadas | Dados cadastrais pertencem ao módulo de Usuários |
| Sessão | Vínculo usado para controlar renovação, confirmação de atividade e encerramento do acesso | Validade de 1 hora e extensão por confirmação propostas no [ADR-005](../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md) (status: Proposto) |
| Access token | Credencial de curta duração usada nas requisições autenticadas | JWT confirmado no HLD; validade de 15 minutos e conteúdo propostos no ADR-005 |
| Refresh token | Credencial usada para renovar o acesso sem novo login | Controle pelo servidor confirmado no HLD; validade de 1 dia, rotação e detecção de reutilização propostas no ADR-005 |
| Perfil e permissão | Informações usadas para autorizar operações | Modelo e fonte de verdade pendentes no [ADR-007](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md) |
| Evento de auditoria | Registro de ações relevantes e seus resultados | Retenção e integridade pendentes no [ADR-008](../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md) |

## Funcionalidades

| Grupo | Requisitos relacionados |
| --- | --- |
| Login e bloqueio | `RF-AUTH-01`, `RF-AUTH-06`, `RF-AUTH-10`, `RF-AUTH-11`, `RF-AUTH-12` e `RF-AUTH-13` |
| Tokens e sessão | `RF-AUTH-02`, `RF-AUTH-03`, `RF-AUTH-04`, `RF-AUTH-05`, `RF-AUTH-18`, `RF-AUTH-19`, `RF-AUTH-20`, `RF-AUTH-23` e `RF-AUTH-25` |
| Senha | `RF-AUTH-07`, `RF-AUTH-08`, `RF-AUTH-14`, `RF-AUTH-15`, `RF-AUTH-16`, `RF-AUTH-17` e `RF-AUTH-24` |
| Autorização | `RF-AUTH-09`, `RF-AUTH-21` e `RF-AUTH-22` |

Os requisitos completos estão em [Requisitos funcionais](requisitos-funcionais.md) e as regras reutilizadas estão em [Regras de negócio](regras-de-negocio.md).

## Integrações

| Dependência | Finalidade | Situação |
| --- | --- | --- |
| Módulo de Usuários | Consultar identidade e situação do usuário | Contrato ainda não documentado |
| Perfis e permissões | Obter dados usados na autorização | Responsabilidade e contrato pendentes no ADR-007 |
| Canal de redefinição de senha | Entregar instruções de redefinição | A fonte legada cita e-mail e SMS; canal e integração permanecem pendentes |
| Plataforma de logs e auditoria | Receber eventos técnicos e funcionais | Arquitetura parcial no HLD; política pendente no ADR-008 |
| API Gateway | Expor e proteger as interfaces públicas | Definido em alto nível no HLD; a fonte legada do módulo cita ALB e Nginx, divergência registrada no [HLD do módulo](hld-do-modulo.md) |
| Redis | Limite de requisições e cache de autorização | Proposto no [ADR-009](../../02-arquitetura/adrs/ADR-009-redis-para-limite-de-requisicoes-e-cache.md) |

## Documentos relacionados

- [HLD do módulo](hld-do-modulo.md)
- [Requisitos funcionais](requisitos-funcionais.md)
- [Regras de negócio](regras-de-negocio.md)
- [Requisitos não funcionais do módulo](../../02-arquitetura/requisitos-nao-funcionais/autenticacao-e-acessos.md)
- [HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md)
- [ADR-005 — Ciclo de vida dos tokens e sessões](../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md)
- [ADR-006 — Proteção e armazenamento de senhas](../../02-arquitetura/adrs/ADR-006-protecao-e-armazenamento-de-senhas.md)
- [ADR-007 — Modelo de autorização](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md)
- [ADR-008 — Retenção e integridade da auditoria](../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md)
- [ADR-009 — Redis para limite de requisições e cache](../../02-arquitetura/adrs/ADR-009-redis-para-limite-de-requisicoes-e-cache.md)

## Pendências

> **PENDENTE:** validar os requisitos, regras, limites numéricos e notificações importados do documento legado.

> **PENDENTE:** documentar, nos artefatos de UX/UI correspondentes, os fluxos, estados, mensagens e referências do Figma para login, recuperação e alteração de senha, confirmação de atividade da sessão e logout.

> **PENDENTE:** elaborar os contratos OpenAPI depois da aprovação dos requisitos e dos ADRs relacionados.

> **PENDENTE:** confirmar a divisão das funcionalidades em Feature Specs antes de criar Tasks de implementação.
