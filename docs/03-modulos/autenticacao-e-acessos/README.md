# Autenticação e Acessos

## Objetivo

O módulo de Autenticação e Acessos valida a identidade dos usuários, mantém o ciclo de vida das sessões e fornece as informações necessárias para que os demais módulos autorizem operações protegidas.

Este Overview reorganiza o conteúdo do documento legado `REQUISITOS - Módulo de Autenticação e Acesso.pdf`. O conteúdo importado permanece **em revisão** até que Produto e os responsáveis técnicos validem as pendências registradas.

## Limites e responsabilidades

### Responsabilidades do módulo

- autenticar usuários por e-mail e senha;
- emitir, renovar e invalidar tokens de acesso e de renovação;
- encerrar sessões;
- iniciar e concluir a redefinição de senha;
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
| Sessão | Vínculo usado para controlar renovação e encerramento do acesso | Estratégia técnica pendente no [ADR-005](../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md) |
| Access token | Credencial de curta duração usada nas requisições autenticadas | JWT confirmado no HLD; conteúdo e duração pendentes no ADR-005 |
| Refresh token | Credencial usada para renovar o acesso sem novo login | Controle pelo servidor confirmado no HLD; rotação e revogação pendentes no ADR-005 |
| Perfil e permissão | Informações usadas para autorizar operações | Modelo e fonte de verdade pendentes no [ADR-007](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md) |
| Evento de auditoria | Registro de ações relevantes e seus resultados | Retenção e integridade pendentes no [ADR-008](../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md) |

## Funcionalidades

| Grupo | Requisitos relacionados |
| --- | --- |
| Login | `RF-A01`, `RF-A08`, `RF-A09` e `RF-A10` |
| Tokens e sessão | `RF-A02`, `RF-A03`, `RF-A04`, `RF-A05`, `RF-A12` e `RF-A13` |
| Senha | `RF-A06` e `RF-A11` |
| Autorização | `RF-A07` e `RF-A14` |

Os requisitos completos estão em [Requisitos funcionais](requisitos-funcionais.md) e as regras reutilizadas estão em [Regras de negócio](regras-de-negocio.md).

## Integrações

| Dependência | Finalidade | Situação |
| --- | --- | --- |
| Módulo de Usuários | Consultar identidade e situação do usuário | Contrato ainda não documentado |
| Perfis e permissões | Obter dados usados na autorização | Responsabilidade e contrato pendentes no ADR-007 |
| Serviço de comunicação | Entregar instruções de redefinição de senha | Canal e responsável ainda não definidos |
| Plataforma de logs e auditoria | Receber eventos técnicos e funcionais | Arquitetura parcial no HLD; política pendente no ADR-008 |
| API Gateway | Expor e proteger as interfaces públicas | Definido em alto nível no HLD |

## Documentos relacionados

- [Requisitos funcionais](requisitos-funcionais.md)
- [Regras de negócio](regras-de-negocio.md)
- [Requisitos não funcionais do módulo](../../02-arquitetura/requisitos-nao-funcionais/autenticacao-e-acessos.md)
- [HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md)
- [ADR-005 — Ciclo de vida dos tokens e sessões](../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md)
- [ADR-006 — Proteção e armazenamento de senhas](../../02-arquitetura/adrs/ADR-006-protecao-e-armazenamento-de-senhas.md)
- [ADR-007 — Modelo de autorização](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md)
- [ADR-008 — Retenção e integridade da auditoria](../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md)

## Pendências

> **PENDENTE:** Produto deve validar os requisitos, regras, limites numéricos e notificações importados do documento legado.

> **PENDENTE:** UX/UI deve documentar os fluxos, estados, mensagens e referências do Figma para login, recuperação e alteração de senha e logout.

> **PENDENTE:** Desenvolvimento deve elaborar os contratos OpenAPI depois da aprovação dos requisitos e dos ADRs relacionados.

> **PENDENTE:** confirmar a divisão das funcionalidades em Feature Specs antes de criar Tasks de implementação.
