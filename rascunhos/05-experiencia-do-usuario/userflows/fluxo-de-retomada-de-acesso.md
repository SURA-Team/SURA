---
tipo: ux
status: rascunho
modulo: autenticacao-e-acessos
area: ux-ui
atualizado_em: 2026-09-27
aprovado_por:
aprovado_em:
tags:
  - tipo/ux
  - status/rascunho
  - modulo/autenticacao-e-acessos
  - area/ux-ui
---

# Fluxo do Usuário — Retomada de Acesso após Encerramento da Sessão

**S.U.R.A. — Autenticação e Acessos**

## 1. Objetivo e escopo

Este documento descreve o fluxo pelo qual o usuário retoma o acesso ao SURA sem digitar novamente o e-mail e a senha, após o encerramento da sessão, mediante desbloqueio local por biometria ou PIN do aparelho.

O fluxo segue a decisão do [ADR-005 — Ciclo de vida dos tokens e sessões](../../../docs/02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md): o desbloqueio local acontece antes do uso do refresh token e é responsabilidade exclusiva do aplicativo.

### Incluído

- Retomada de acesso com desbloqueio local bem-sucedido;
- desbloqueio recusado;
- desbloqueio cancelado pelo usuário;
- aparelho sem biometria nem PIN configurados;
- falha da renovação por refresh token expirado, revogado ou inválido;
- ausência de conexão antes do envio da renovação;
- perda de conexão durante a renovação;
- direcionamento ao login por e-mail e senha quando a retomada não puder ser concluída.

### Fora do escopo

- Renovação do access token enquanto a sessão permanece ativa;
- implementação do desbloqueio local no aplicativo;
- definição das telas, dos componentes, das propriedades visuais e das mensagens;
- fluxo de confirmação de atividade da sessão, descontinuado pelo `ADR-005`;
- tela de sessões ativas.

## 2. Perfis envolvidos

| Perfil | Participação |
| --- | --- |
| Usuário | Solicita a retomada de acesso e realiza ou cancela o desbloqueio local. |
| Aplicativo | Verifica a disponibilidade do desbloqueio local, solicita a autenticação do aparelho e somente depois do sucesso usa o refresh token. |
| Serviço de Autenticação e Acessos | Valida o refresh token e, quando ele for aceito, cria uma nova sessão e devolve as credenciais renovadas. |
| Sistema operacional do aparelho | Executa o desbloqueio por biometria ou PIN configurado no próprio aparelho. |

## 3. Visão geral

| Etapa | Resultado esperado |
| --- | --- |
| Sessão encerrada | O aplicativo identifica que o acesso autenticado não pode continuar na sessão anterior. |
| Verificação local | O aplicativo verifica se o aparelho possui biometria ou PIN configurado. |
| Desbloqueio local | O sistema operacional solicita a biometria ou o PIN do aparelho. |
| Renovação | Somente após o desbloqueio bem-sucedido, o aplicativo usa o refresh token para solicitar a retomada. |
| Conclusão | O acesso é restabelecido ou o usuário é direcionado ao login por e-mail e senha. |

## 4. Pré-condições

- A sessão anterior foi encerrada por inatividade ou pelo teto absoluto;
- o aplicativo possui um refresh token associado ao usuário, à sessão anterior e ao dispositivo;
- o usuário não realizou logout depois da emissão desse refresh token;
- o aplicativo pode solicitar o desbloqueio local configurado no aparelho.

Quando essas condições não forem atendidas, o fluxo termina no login por e-mail e senha.

## 5. Fluxo principal — retomada com desbloqueio bem-sucedido

1. O usuário tenta acessar ou continuar usando uma área autenticada do SURA após o encerramento da sessão.
2. O aplicativo identifica que a sessão anterior foi encerrada e que existe um refresh token disponível para tentar a retomada.
3. O aplicativo verifica que o aparelho possui biometria ou PIN configurado.
4. O aplicativo solicita ao sistema operacional o desbloqueio local do aparelho.
5. O sistema operacional apresenta ao usuário a opção de desbloqueio disponível.
6. O usuário conclui o desbloqueio local com sucesso.
7. O aplicativo confirma que existe conexão antes de iniciar a renovação.
8. Somente depois do desbloqueio e da verificação da conexão, o aplicativo envia o refresh token para renovação.
9. O Serviço de Autenticação e Acessos aceita o refresh token, cria uma nova sessão e emite novas credenciais de acesso.
10. O aplicativo substitui as credenciais anteriores pelas novas.
11. O aplicativo restabelece o acesso do usuário ao SURA.

## 6. Fluxos alternativos e bloqueios

### 6.1 Desbloqueio recusado

1. O sistema operacional recusa a tentativa de desbloqueio por biometria ou PIN.
2. O aplicativo não envia o refresh token.
3. O aplicativo direciona o usuário ao login por e-mail e senha.

### 6.2 Desbloqueio cancelado

1. O usuário cancela a solicitação de desbloqueio local.
2. O aplicativo não envia o refresh token.
3. O aplicativo direciona o usuário ao login por e-mail e senha.

### 6.3 Aparelho sem biometria nem PIN configurados

1. O aplicativo identifica que não existe biometria nem PIN configurado no aparelho.
2. O aplicativo não apresenta uma tentativa de retomada e não envia o refresh token.
3. O aplicativo direciona o usuário ao login por e-mail e senha.

### 6.4 Refresh token expirado, revogado ou inválido

1. O usuário conclui o desbloqueio local com sucesso.
2. O aplicativo envia o refresh token para renovação.
3. O Serviço de Autenticação e Acessos rejeita a renovação sem expor o motivo específico da falha.
4. O aplicativo não restabelece o acesso e direciona o usuário ao login por e-mail e senha.

### 6.5 Retomada indisponível por evento de segurança ou de conta

A retomada também termina no login por e-mail e senha quando:

- o usuário realizou logout;
- a senha foi alterada ou redefinida;
- o dispositivo foi revogado;
- a reutilização de um refresh token substituído marcou a sessão como comprometida;
- a situação do usuário deixou de permitir autenticação.

Nesses casos, o aplicativo não mantém o acesso com as credenciais anteriores.

### 6.6 Sem conexão antes da renovação

1. O usuário conclui o desbloqueio local com sucesso.
2. Antes de enviar o refresh token, o aplicativo identifica que não existe conexão.
3. O aplicativo não envia o refresh token e informa que é necessário conectar-se à internet.
4. O usuário seleciona **Tentar novamente**.
5. O aplicativo reinicia o fluxo pelo desbloqueio local.

### 6.7 Conexão perdida durante a renovação

1. O usuário conclui o desbloqueio local e o aplicativo envia o refresh token.
2. A conexão é perdida antes que o aplicativo receba a resposta da renovação.
3. O aplicativo não repete automaticamente a solicitação com o mesmo refresh token.
4. O aplicativo informa que não foi possível retomar o acesso e direciona o usuário ao login por e-mail e senha.

## 7. Resultados do fluxo

| Condição | Uso do refresh token | Destino |
| --- | --- | --- |
| Desbloqueio local bem-sucedido e refresh token aceito | Sim, depois do desbloqueio | Área autenticada do SURA |
| Desbloqueio recusado | Não | Login por e-mail e senha |
| Desbloqueio cancelado | Não | Login por e-mail e senha |
| Aparelho sem biometria nem PIN | Não | Login por e-mail e senha |
| Refresh token expirado, revogado ou inválido | Sim, depois do desbloqueio, mas a renovação falha | Login por e-mail e senha |
| Logout, alteração ou redefinição de senha, revogação do dispositivo ou comprometimento | Não deve manter o acesso | Login por e-mail e senha |
| Sem conexão antes da renovação | Não | Nova tentativa iniciada pelo desbloqueio local |
| Conexão perdida durante a renovação | O envio pode ter ocorrido; não repetir automaticamente | Login por e-mail e senha |

## 8. Regras gerais

- O desbloqueio usa a biometria ou o PIN do aparelho; este fluxo não define um PIN próprio do SURA.
- O aplicativo nunca usa o refresh token para retomar uma sessão encerrada antes de um desbloqueio local bem-sucedido.
- Recusar ou cancelar o desbloqueio não envia o refresh token.
- A falha da renovação apresenta um resultado neutro ao usuário e não informa se o refresh token expirou, foi revogado, foi reutilizado ou pertence a uma cadeia comprometida.
- A ausência de conexão detectada antes da renovação permite nova tentativa, que reinicia pelo desbloqueio local.
- A perda de conexão depois do envio da renovação não permite repetição automática com o mesmo refresh token, porque o servidor pode ter processado e rotacionado o token sem que o aplicativo tenha recebido a resposta.
- A retomada bem-sucedida cria uma nova sessão; ela não reabre a sessão encerrada.
- O aplicativo não exibe aviso local de inatividade iminente. Quando a sessão for encerrada, o usuário segue diretamente para o fluxo de retomada de acesso.
- Este fluxo não inclui confirmação de atividade nem chamada de ping para manter a sessão.

## Referências

- [ADR-005 — Ciclo de vida dos tokens e sessões](../../../docs/02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md), decisão aprovada que define sessão deslizante, desbloqueio local e retomada com refresh token;
- [TASK-UX-009 — Especificar o desbloqueio local e remover o fluxo de confirmação de atividade](../../../docs/09-tasks/ux-ui/task-ux-009-desbloqueio-local-e-remocao-da-confirmacao.md), task aprovada que solicita este fluxo;
- [TASK-AUTH-019 — Identificador de dispositivo e desbloqueio local no aplicativo](../../../docs/09-tasks/frontend/task-auth-019-dispositivo-e-desbloqueio-local.md), implementação prevista no aplicativo;
- [FEAT-AUTH-002 — Renovação do acesso com rotação do refresh token](../../../docs/03-modulos/autenticacao-e-acessos/features/feat-auth-002-renovacao-do-acesso.md), documento em revisão usado somente como referência complementar para a renovação.

## Pendências

> **PENDENTE:** os mapas `Área — UX/UI` e `Módulo — Autenticação e Acessos`, exigidos pelo rodapé documental, não existem nesta branch. Os links foram mantidos para o caminho previsto pelas convenções do vault.

---

**Área:** [UX/UI](../../../docs/00-governanca/areas/area-ux-ui.md) · **Módulo:** [Autenticação e Acessos](../../../docs/00-governanca/areas/modulo-autenticacao-e-acessos.md)
