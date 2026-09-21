# ADR-005 — Ciclo de vida dos tokens e sessões

- Status: Proposto
- Data: 2026-09-21
- Decisores: Tech Lead, Segurança e responsáveis pelos módulos de Autenticação e Usuários

## Contexto

O HLD define autenticação própria com access tokens JWT de curta duração e refresh tokens controlados pelo servidor. O documento legado do módulo propõe access token com 15 minutos, refresh token com 1 hora e vínculo com usuário e sessão, mas deixa em aberto rotação, vínculo com dispositivo, revogação e tratamento de comprometimento.

Essas escolhas afetam segurança, experiência, armazenamento de sessões, validação no API Gateway e nos serviços e capacidade de encerrar acessos.

## Decisão

> **PENDENTE:** aprovar conjuntamente:
>
> - duração do access token e do refresh token;
> - conteúdo mínimo do access token e origem das informações de autorização;
> - formato do refresh token e forma de armazenamento do seu verificador;
> - rotação a cada uso e detecção de reutilização;
> - escopo da revogação por sessão, dispositivo ou usuário;
> - algoritmo de assinatura, custódia e rotação de chaves;
> - comportamento quando perfil, permissões ou situação do usuário mudarem.

Enquanto o ADR não for aceito, os valores de 15 minutos e 1 hora permanecem apenas como propostas do documento legado e não devem ser tratados como contrato.

## Consequências

- Requisitos de emissão, renovação, logout e redefinição de senha não podem ter contrato técnico finalizado antes desta decisão;
- A estratégia escolhida determinará dados de sessão, pontos de consulta e impacto de revogação;
- Tempos menores reduzem a janela de uso indevido, mas aumentam renovações e dependência da disponibilidade do serviço;
- Rotação e detecção de reutilização aumentam proteção contra furto de refresh token e também a complexidade de estado e concorrência;
- Mudanças posteriores em claims ou chaves exigirão compatibilidade e plano de rotação.

## Alternativas consideradas

- **Access token JWT e refresh token opaco com verificador no servidor:** facilita revogação e evita expor estrutura no refresh token, ao custo de persistência e consulta na renovação;
- **Access token e refresh token em JWT:** reduz a necessidade de interpretar um token opaco, mas ainda exige estado para revogação segura e aumenta o cuidado com claims e chaves;
- **Refresh token estável até expirar:** implementação mais simples, com maior janela de reutilização após comprometimento;
- **Rotação do refresh token com detecção de reutilização:** reduz a janela de ataque, com maior complexidade de concorrência e recuperação;
- **Permissões completas no access token:** reduz consultas, mas pode manter autorização desatualizada até a expiração;
- **Token com identidade e consulta de autorização no serviço:** reflete alterações mais rapidamente, mas adiciona dependência e latência.

## Critérios para decisão

- modelo de ameaça e tempo aceitável para revogar acessos;
- experiência esperada para duração da sessão;
- disponibilidade e latência permitidas na renovação e autorização;
- frequência de mudança de perfis, permissões e situação do usuário;
- capacidade operacional para rotação de chaves e resposta a incidentes.

## Referências

- [HLD geral do SURA](../hld/hld-geral-sura.md)
- [Overview de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/README.md)
- [Requisitos funcionais](../../03-modulos/autenticacao-e-acessos/requisitos-funcionais.md)
- [Requisitos não funcionais](../requisitos-nao-funcionais/autenticacao-e-acessos.md)
- [ADR-007 — Modelo de autorização](ADR-007-modelo-de-autorizacao.md)
