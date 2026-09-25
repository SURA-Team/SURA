---
tipo: adr
status: aprovado
identificador: ADR-005
decisao: aceito
modulo: autenticacao-e-acessos
area: arquitetura
atualizado_em: 2026-09-23
aprovado_por: Eduardo Kipper
aprovado_em: 2026-09-23
tags:
  - tipo/adr
  - status/aprovado
  - decisao/aceito
  - modulo/autenticacao-e-acessos
  - area/arquitetura
---

# ADR-005 — Ciclo de vida dos tokens e sessões

| Campo | Valor |
|---|---|
| Status | Aceito |
| Data | 2026-09-23 |
| Decisores | Eduardo Kipper |

## Contexto

O [HLD geral do SURA](../hld/hld-geral-sura.md) define autenticação própria com access tokens JWT de curta duração e refresh tokens controlados pelo servidor.

A fonte legada propunha sessão de 1 hora estendida por uma **confirmação de atividade** explícita: passado um intervalo, o aplicativo perguntava ao usuário se ele continuava presente. Esse desenho foi implementado e está registrado no contrato e nas regras do módulo. Ele interrompe quem está com o aplicativo em uso e, na operação da Rede Andrade, o SURA é usado ao longo de todo o turno.

Duas decisões tomadas fora deste ADR condicionam o desenho: o [ADR-007](ADR-007-modelo-de-autorizacao.md) coloca perfis e permissões sob Estrutura Organizacional e define que o access token carrega apenas papéis, e o [ADR-009](ADR-009-redis-para-limite-de-requisicoes-e-cache.md) coloca em Redis os contadores de limite e o cache de autorização.

## Decisão

### Validades

| Elemento | Validade |
|---|---|
| Access token | 15 minutos (900 s) |
| Inatividade da sessão | 30 minutos (1800 s) |
| Teto absoluto da sessão | 12 horas (43200 s) |
| Refresh token | 7 dias (604800 s) |

### Sessão deslizante

A sessão é renovada pelo **uso**, não por confirmação do usuário:

- cada requisição autenticada bem-sucedida renova a janela de inatividade de 30 minutos;
- 30 minutos sem nenhuma requisição encerram a sessão;
- independentemente da atividade, a sessão termina 12 horas após sua criação, pelo teto absoluto;
- não existe confirmação de atividade, nem operação de ping, nem aviso de expiração emitido pelo backend.

O teto de 12 horas cobre um turno longo inteiro sem interromper o trabalho, e a janela de 30 minutos limita a exposição de um aparelho deixado sem supervisão.

### Assinatura e chaves

O access token é um JWT assinado em **RS256**. Somente a Auth API detém a chave privada; qualquer serviço verifica o token com a chave pública, sem compartilhar segredo.

A chave pública é publicada pela Auth API para consumo dos demais serviços. A rotação ocorre pela publicação de um novo par, com as duas chaves públicas válidas durante a janela de transição, até que todo token assinado com a chave anterior tenha expirado. A chave privada permanece no AWS Secrets Manager, com a rotação de 90 dias prevista na [seção 7 do HLD geral do SURA](../hld/hld-geral-sura.md#7-segurança-e-lgpd).

### Access token

Claims: `sub`, `sessionId`, `roles`, `iat`, `exp`, `iss` e `aud`.

O token **não** carrega permissões. Elas são resolvidas a cada requisição pela Auth API, conforme o ADR-007.

### Refresh token e dispositivo

- Valor opaco, gerado por gerador criptograficamente seguro;
- somente o hash é persistido, em SHA-256 com pepper mantido em segredo gerenciado; o valor bruto nunca é gravado;
- vinculado a **usuário, sessão e dispositivo**;
- rotacionado a cada renovação bem-sucedida: o token atual é revogado, um novo é emitido e `replacedByTokenId` rastreia a substituição;
- o uso de um token já substituído é tratado como suspeita de comprometimento: a cadeia de tokens da sessão é revogada, a sessão é marcada como comprometida e um evento de segurança é registrado.

O identificador de dispositivo é gerado pelo aplicativo no primeiro uso, como valor aleatório, e guardado no armazenamento seguro do aparelho. Não deriva de identificador do sistema operacional nem de características do aparelho, e não constitui dado pessoal.

### Renovação

A renovação usa o refresh token e tem dois efeitos, conforme o estado da sessão:

| Estado da sessão | Efeito |
|---|---|
| Ativa | Emite novo access token e renova a janela de inatividade |
| Encerrada por inatividade ou pelo teto | Cria uma **nova sessão** e emite novo access token |

Em ambos os casos o refresh token é rotacionado.

A renovação é negada quando o refresh token estiver expirado, revogado ou pertencer a uma cadeia comprometida, quando o dispositivo tiver sido revogado, ou quando o usuário não estiver em situação compatível. Ocorre como alternativa após a expiração do access token ou após HTTP 401 por token expirado, nunca por temporizador, e é protegida por limite de requisições por identidade em Redis, conforme `RNF-SEG-08` e o ADR-009.

### Retorno sem digitar a senha

Encerrada a sessão, o aplicativo pode iniciar uma nova sem pedir e-mail e senha, desde que o usuário faça o **desbloqueio local por biometria ou PIN do aparelho** antes de o refresh token ser usado.

Esse desbloqueio é um controle do cliente: o backend não o verifica e não tem como verificá-lo — ele apenas recebe um refresh token válido. A obrigação de exigir o desbloqueio pertence ao aplicativo e deve constar da especificação de UX/UI e da Task correspondente.

A senha volta a ser exigida quando:

- o refresh token completar 7 dias;
- o usuário fizer logout;
- a senha for alterada ou redefinida, conforme `RN-AUTH-10` e o [ADR-014](ADR-014-recuperacao-senha-codigo-seis-digitos.md);
- o dispositivo for revogado;
- a reutilização de um refresh token substituído marcar a sessão como comprometida.

### Mudança durante a sessão

| O que muda | Quando passa a valer |
|---|---|
| Permissões | Imediatamente, por invalidação do cache de autorização |
| Papéis (`roles`) | Na próxima renovação do access token, em até 15 minutos |
| Inativação do usuário | Imediatamente: todas as sessões e refresh tokens são revogados |

A revogação pode ser feita por sessão, por dispositivo ou por usuário.

## Consequências

### Sobre o acervo existente

Esta decisão **descontinua a confirmação de atividade da sessão**, hoje implementada. A execução está na [TASK-DOC-018](../../09-tasks/documentacao/task-doc-018-descontinuar-confirmacao-de-atividade.md) e alcança:

| Documento | Efeito |
|---|---|
| [Contrato OpenAPI de Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml) | Remover `POST /auth/session/confirm-activity`, a operação `confirmSessionActivity`, os campos `activityPromptAfter` e `requiresActivityConfirmation` e o código `AUTH_CONFIRM_ACTIVITY_FAILED`; atualizar `expiresIn`, `refreshExpiresIn` e `sessionExpiresIn` |
| [Regras de negócio de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/regras-de-negocio.md) | Descontinuar `RN-AUTH-34`, `RN-AUTH-36` e `RN-AUTH-37` |
| [Requisitos funcionais de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/requisitos-funcionais.md) | Descontinuar `RF-AUTH-25` |
| [FEAT-AUTH-003 — Confirmação de atividade da sessão](../../03-modulos/autenticacao-e-acessos/features/feat-auth-003-confirmacao-de-atividade-da-sessao.md) | Marcar como descontinuada |
| [HLD do módulo de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/hld-do-modulo.md) | Reescrever a seção 6.3, remover a operação da seção 7 e os eventos `SessionActivityConfirmationRequested` e `SessionActivityConfirmed` da seção 10 |
| [FEAT-AUTH-001](../../03-modulos/autenticacao-e-acessos/features/feat-auth-001-login-por-email-e-senha.md) e [FEAT-AUTH-004](../../03-modulos/autenticacao-e-acessos/features/feat-auth-004-encerramento-de-sessao.md) | Remover as referências à janela de confirmação e ao critério de aceite correspondente |

Os identificadores descontinuados não devem ser reutilizados.

### Sobre o comportamento

- A sessão deixa de exigir qualquer ação do usuário: quem trabalha não é interrompido, e quem para por 30 minutos perde o acesso;
- o backend não emite mais aviso de expiração iminente; um aviso local no aplicativo, se desejado, é decisão de UX e não depende de rota;
- a Auth API passa a gravar o instante da última atividade de cada sessão, o que significa uma escrita por requisição autenticada — é o principal custo desta decisão e precisa ser considerado no dimensionamento;
- a renovação deixa de ser negada por sessão expirada: ela passa a criar sessão nova, o que muda o comportamento hoje implementado;
- o refresh token de 7 dias amplia a janela em que um aparelho perdido mantém acesso. A contenção passa a depender do desbloqueio local do aparelho e da revogação por dispositivo;
- o desbloqueio biométrico não é verificável pelo backend, de modo que a garantia é do aplicativo. Um cliente que não o implemente reduz a proteção sem que o servidor perceba;
- a validação do access token não exige segredo compartilhado: qualquer serviço verifica a assinatura com a chave pública, e apenas a Auth API emite tokens;
- a rotação obriga o cliente a evitar renovações simultâneas com o mesmo refresh token, sob risco de falso positivo na detecção de reutilização;
- a revogação por dispositivo viabiliza uma tela de sessões ativas, ainda não especificada em nenhuma Feature Spec.

## Alternativas consideradas

Sobre o desenho da sessão:

- **Janela fixa com confirmação de atividade:** desenho da fonte legada, já implementado, rejeitado por interromper o usuário com o aplicativo em uso;
- **Inatividade deslizante sem teto absoluto:** rejeitada por permitir que uma sessão viva indefinidamente enquanto houver atividade;
- **Inatividade deslizante mais confirmação no teto:** rejeitada por manter dois conceitos de sessão convivendo;
- **Eliminar o conceito de sessão:** rejeitada por remover a capacidade de encerrar o acesso sem esperar o refresh token expirar;
- **Reaproveitar `/auth/session/confirm-activity` como ping opcional:** rejeitada por manter uma rota cujo propósito deixou de existir.

Sobre validade e retorno:

- **Inatividade de 15 minutos com teto de 8 horas:** preterida por pedir nova autenticação de quem alterna entre o sistema e tarefas fora dele;
- **Inatividade de 1 hora ou de 8 horas:** preteridas por deixar um aparelho desbloqueado utilizável por tempo excessivo após a pessoa sair;
- **Refresh token de 1 dia:** valor da proposta anterior, preterido por exigir a digitação diária de uma senha de quatro classes, conforme o [ADR-006](ADR-006-protecao-e-armazenamento-de-senhas.md);
- **Refresh token de 30 dias:** rejeitado por ampliar demais a janela de um aparelho perdido;
- **Refresh token terminando junto com a sessão:** rejeitado por obrigar a digitar a senha a cada 12 horas.

Sobre assinatura:

- **HS256 com segredo compartilhado:** proposta original, rejeitada porque todo serviço capaz de verificar o token passaria a poder emitir tokens válidos;
- **ES256:** equivalente a RS256 quanto ao segredo compartilhado, preterido por suporte menos difundido em bibliotecas e ferramentas de depuração;
- **HS256 verificado apenas no gateway:** rejeitado por concentrar toda a confiança da autenticação em um único ponto.

Sobre dispositivo:

- **Refresh token sem vínculo com dispositivo:** rejeitado por impedir o encerramento de acesso de um aparelho específico;
- **Vínculo com dispositivo mais limite de sessões simultâneas:** rejeitado por derrubar acesso legítimo de quem usa celular e desktop ao mesmo tempo;
- **Identificador fornecido pelo sistema operacional ou derivado do aparelho:** rejeitados por variação entre plataformas, tratamento como dado pessoal e colisão entre aparelhos iguais de uma mesma frota.

## Critérios de revisão

Reavaliar se a escrita do instante de última atividade a cada requisição impactar o desempenho da Auth API, se o teto de 12 horas não cobrir alguma escala praticada pela Rede Andrade, ou se o desbloqueio local mostrar-se insuficiente para a janela de 7 dias do refresh token.

## Referências

- [HLD geral do SURA](../hld/hld-geral-sura.md), seção 7;
- [HLD do módulo de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/hld-do-modulo.md), seções 6.3, 7 e 10;
- [Overview de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/README.md);
- [Contrato OpenAPI de Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml);
- [Regras de negócio de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/regras-de-negocio.md), `RN-AUTH-01`, `RN-AUTH-03`, `RN-AUTH-10`, `RN-AUTH-34`, `RN-AUTH-36` e `RN-AUTH-37`;
- [Requisitos funcionais de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/requisitos-funcionais.md), `RF-AUTH-25`;
- [Requisitos não funcionais de Autenticação e Acessos](../requisitos-nao-funcionais/autenticacao-e-acessos.md), `RNF-SEG-08`;
- [ADR-006 — Proteção e armazenamento de senhas](ADR-006-protecao-e-armazenamento-de-senhas.md);
- [ADR-007 — Modelo de autorização](ADR-007-modelo-de-autorizacao.md);
- [ADR-009 — Redis para limite de requisições e cache](ADR-009-redis-para-limite-de-requisicoes-e-cache.md);
- [ADR-013 — Identidade e papéis na autenticação](ADR-013-identidade-e-papeis-na-autenticacao.md);
- [ADR-014 — Recuperação de senha com código de seis dígitos](ADR-014-recuperacao-senha-codigo-seis-digitos.md);
- [ADR-016 — Mutações de colaboradores no Serviço de Usuários](ADR-016-mutacoes-colaboradores-servico-usuarios.md);
- [TASK-AUTH-014 — Migrar a assinatura do access token para RS256](../../09-tasks/backend/task-auth-014-migrar-assinatura-para-rs256.md);
- [TASK-AUTH-015 — Implementar a sessão deslizante e remover a confirmação de atividade](../../09-tasks/backend/task-auth-015-sessao-deslizante.md);
- [TASK-AUTH-016 — Vincular o refresh token ao dispositivo](../../09-tasks/backend/task-auth-016-refresh-token-por-dispositivo.md).

---

**Área:** [Arquitetura](../../00-governanca/areas/area-arquitetura.md) · **Módulo:** [Autenticação e Acessos](../../00-governanca/areas/modulo-autenticacao-e-acessos.md)
