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

# Especificação de UX/UI — Retomada de Acesso

**S.U.R.A. — Autenticação e Acessos**

## 1. Objetivo e escopo

Esta especificação define os estados da interface para retomar o acesso após o encerramento da sessão, usando biometria ou PIN do aparelho antes da renovação. Também registra os estados de validação de senha diretamente relacionados à `TASK-UX-009`.

### Incluído

- Início da retomada após o encerramento da sessão;
- desbloqueio local pela interface nativa do aparelho;
- processamento da retomada;
- desbloqueio bem-sucedido, recusado ou cancelado;
- aparelho sem biometria nem PIN configurados;
- refresh token expirado, revogado ou inválido;
- ausência de conexão antes do envio da renovação;
- perda de conexão durante a renovação;
- retorno ao login quando a retomada não puder ser concluída;
- estados de composição e tamanho da senha no login, cadastro, alteração e redefinição.

### Fora do escopo

- Implementação no aplicativo ou no backend;
- propriedades visuais, medidas, cores, tipografia e ícones;
- tela de sessões ativas;
- conteúdo do e-mail de recuperação de senha.

## 2. Decisões de experiência

1. **Não existe aviso local de inatividade iminente.** Quando a sessão termina, o aplicativo inicia a retomada somente quando o usuário tenta acessar ou continuar em uma área autenticada.
2. **Não existe confirmação de atividade.** O aplicativo não apresenta temporizador, aviso, diálogo ou ação para manter a sessão ativa.
3. **O desbloqueio é nativo do aparelho.** O aplicativo solicita a biometria ou o PIN configurado no sistema operacional e não cria um PIN próprio do SURA.
4. **O refresh token só é usado depois do desbloqueio local bem-sucedido.** Recusa ou cancelamento não inicia a renovação.
5. **A falha da retomada é neutra.** A interface não informa se o refresh token expirou, foi revogado, foi reutilizado ou pertence a uma cadeia comprometida.
6. **A retomada bem-sucedida não exige confirmação adicional.** O aplicativo restabelece o acesso sem apresentar uma tela de sucesso.
7. **A ausência de conexão antes do envio permite nova tentativa.** O refresh token não é enviado e a nova tentativa reinicia pelo desbloqueio local.
8. **A perda de conexão durante a renovação exige login.** O aplicativo não repete automaticamente a solicitação com o mesmo refresh token, pois o servidor pode ter processado e rotacionado o token sem que a resposta tenha chegado ao aparelho.

## 3. Visão geral dos estados

| Estado | Entrada | Saída |
| --- | --- | --- |
| Sessão encerrada | O usuário tenta continuar em uma área autenticada | Verificação do desbloqueio local |
| Desbloqueio local indisponível | O aparelho não possui biometria nem PIN | Login por e-mail e senha |
| Aguardando desbloqueio | O aparelho permite autenticação local | Processamento, recusa ou cancelamento |
| Sem conexão antes da renovação | O desbloqueio terminou, mas o aplicativo está sem conexão | Nova tentativa pelo desbloqueio local |
| Retomando acesso | O desbloqueio local foi concluído | Acesso restabelecido ou login |
| Conexão perdida durante a renovação | A solicitação foi enviada, mas a resposta não chegou | Login por e-mail e senha |
| Acesso restabelecido | A renovação foi aceita | Retorno à área autenticada |
| Login necessário | A retomada não pôde ser concluída | Login por e-mail e senha |

## 4. Estados da retomada de acesso

### 4.1 Sessão encerrada

**Quando ocorre:** o usuário tenta acessar ou continuar usando uma área autenticada depois que a sessão foi encerrada por inatividade ou pelo teto absoluto.

**Comportamento da interface:**

- Não apresentar aviso anterior ao encerramento da sessão.
- Não apresentar diálogo de confirmação de atividade.
- Verificar se existe uma forma de desbloqueio local configurada no aparelho.
- Se o desbloqueio estiver disponível, abrir a solicitação nativa.
- Se o desbloqueio não estiver disponível, seguir diretamente para o estado **Login necessário**.

### 4.2 Aguardando desbloqueio local

**Quando ocorre:** o aparelho possui biometria ou PIN configurado e o aplicativo solicita a autenticação local.

**Comportamento da interface:**

- Usar a interface nativa do sistema operacional.
- Apresentar o texto de desbloqueio definido na [seção 6 de Conteúdo e Mensagens — Recuperação e Política de Senha](../conteudo-e-mensagens/mensagens-de-recuperacao-e-politica-de-senha.md#6-mensagens-da-retomada-de-acesso).
- Não exibir, capturar nem armazenar o dado biométrico ou o PIN.
- Aguardar o resultado antes de enviar o refresh token.

**Transições:**

| Resultado | Próximo estado |
| --- | --- |
| Desbloqueio concluído e conexão disponível | **Retomando acesso** |
| Desbloqueio concluído e sem conexão | **Sem conexão antes da renovação** |
| Desbloqueio recusado | **Login necessário** |
| Solicitação cancelada | **Login necessário** |

### 4.3 Desbloqueio local indisponível

**Quando ocorre:** o aparelho não possui biometria nem PIN configurado.

**Comportamento da interface:**

- Não enviar o refresh token.
- Não exigir que o usuário configure biometria ou PIN para prosseguir naquele momento.
- Abrir o login por e-mail e senha.
- Apresentar a orientação de retorno ao login definida na [seção 6 de Conteúdo e Mensagens — Recuperação e Política de Senha](../conteudo-e-mensagens/mensagens-de-recuperacao-e-politica-de-senha.md#6-mensagens-da-retomada-de-acesso).

### 4.4 Sem conexão antes da renovação

**Quando ocorre:** o usuário concluiu o desbloqueio local, mas o aplicativo identifica a ausência de conexão antes de enviar o refresh token.

**Comportamento da interface:**

- Não enviar o refresh token.
- Encerrar qualquer indicador de processamento da retomada.
- Apresentar o título, a mensagem e a ação definidos para esse estado na [seção 6 de Conteúdo e Mensagens — Recuperação e Política de Senha](../conteudo-e-mensagens/mensagens-de-recuperacao-e-politica-de-senha.md#6-mensagens-da-retomada-de-acesso).
- Ao selecionar **Tentar novamente**, reiniciar o fluxo pelo estado **Aguardando desbloqueio local**.
- Não direcionar automaticamente ao login enquanto a renovação ainda não tiver sido enviada.

### 4.5 Retomando acesso

**Quando ocorre:** o desbloqueio local foi concluído e o aplicativo iniciou a renovação.

**Comportamento da interface:**

- Apresentar indicador de carregamento acompanhado do texto definido na [seção 6 de Conteúdo e Mensagens — Recuperação e Política de Senha](../conteudo-e-mensagens/mensagens-de-recuperacao-e-politica-de-senha.md#6-mensagens-da-retomada-de-acesso).
- Bloquear novos envios enquanto a renovação estiver em andamento.
- Não permitir que duas telas iniciem renovações concorrentes com o mesmo refresh token.
- Não exibir token, código técnico, resposta da API ou motivo interno de falha.

**Transições:**

| Resultado | Próximo estado |
| --- | --- |
| Renovação aceita | **Acesso restabelecido** |
| Refresh token expirado, revogado ou inválido | **Login necessário** |
| Sessão ou cadeia de tokens comprometida | **Login necessário** |
| Dispositivo revogado ou situação do usuário incompatível | **Login necessário** |
| Conexão perdida antes do recebimento da resposta | **Conexão perdida durante a renovação** |

### 4.6 Conexão perdida durante a renovação

**Quando ocorre:** o aplicativo enviou o refresh token, mas perdeu a conexão antes de receber a resposta da renovação.

**Comportamento da interface:**

- Encerrar o indicador de processamento.
- Não repetir automaticamente a renovação com o mesmo refresh token.
- Apresentar a mensagem e a ação definidas para esse estado na [seção 6 de Conteúdo e Mensagens — Recuperação e Política de Senha](../conteudo-e-mensagens/mensagens-de-recuperacao-e-politica-de-senha.md#6-mensagens-da-retomada-de-acesso).
- Ao selecionar **Ir para o login**, abrir o login por e-mail e senha.
- Não informar se o servidor chegou a processar ou rotacionar o refresh token.

### 4.7 Acesso restabelecido

**Quando ocorre:** a renovação foi aceita e o aplicativo recebeu novas credenciais.

**Comportamento da interface:**

- Encerrar o estado de carregamento.
- Restabelecer o acesso à área autenticada que o usuário tentou utilizar.
- Não apresentar tela, modal ou mensagem de sucesso.
- Não solicitar novamente e-mail, senha, biometria ou PIN nessa retomada.

### 4.8 Login necessário

**Quando ocorre:**

- O desbloqueio foi recusado ou cancelado;
- o aparelho não possui biometria nem PIN;
- o refresh token expirou, foi revogado ou foi rejeitado;
- a conexão foi perdida durante a renovação;
- houve logout, alteração ou redefinição de senha;
- o dispositivo foi revogado;
- a sessão foi marcada como comprometida;
- a situação do usuário deixou de permitir autenticação.

**Comportamento da interface:**

- Encerrar qualquer estado de carregamento da retomada.
- Abrir o login por e-mail e senha.
- Apresentar a orientação de retorno ao login definida na [seção 6 de Conteúdo e Mensagens — Recuperação e Política de Senha](../conteudo-e-mensagens/mensagens-de-recuperacao-e-politica-de-senha.md#6-mensagens-da-retomada-de-acesso).
- Não informar o motivo técnico que impediu a retomada.

## 5. Estados de validação da senha

As mensagens completas e suas regras de uso estão no documento em elaboração [Conteúdo e Mensagens — Recuperação e Política de Senha](../conteudo-e-mensagens/mensagens-de-recuperacao-e-politica-de-senha.md). As decisões abaixo se apoiam no `ADR-006` e no `ADR-011`, não no status documental desse rascunho relacionado.

### 5.1 Estado inicial

- Manter a senha oculta conforme o comportamento seguro do campo.
- Não apresentar erro antes de o usuário interagir com o campo.
- No cadastro, alteração e redefinição, apresentar os requisitos de composição associados ao campo da nova senha.
- No login, não reavaliar a composição da senha existente.

### 5.2 Requisito de composição ausente

**Aplicável a:** cadastro, nova senha na alteração e nova senha na redefinição.

**Comportamento da interface:**

- Atualizar a indicação dos requisitos enquanto o usuário digita.
- Informar separadamente cada requisito ainda não atendido: tamanho mínimo, letra maiúscula, letra minúscula, número e símbolo.
- Não usar apenas “Senha fraca” ou “Senha inválida”.
- Não repetir total ou parcialmente a senha na mensagem.
- Impedir o envio enquanto algum requisito obrigatório não for atendido.

### 5.3 Senha muito longa

**Aplicável a:**

- login;
- cadastro;
- senha atual, nova senha e confirmação na alteração;
- nova senha e confirmação na redefinição.

**Comportamento da interface:**

- Aceitar entradas com até 72 bytes em UTF-8.
- Ao exceder o limite, apresentar **Sua senha é muito longa.**
- Impedir o envio enquanto a entrada exceder o limite.
- Não cortar, truncar ou alterar automaticamente a senha.
- Não apresentar o valor digitado nem explicar o limite em bytes ao usuário.

### 5.4 Senha válida no cliente

- Remover mensagens de requisitos que já foram atendidos.
- Permitir o envio quando todas as regras aplicáveis ao contexto forem atendidas.
- Manter o backend como fonte de verdade da validação.
- Se o backend recusar a senha, apresentar somente uma mensagem segura sobre a regra não atendida, sem incluir o valor recebido.

## 6. Acessibilidade

- Associar cada mensagem de validação ao respectivo campo de senha.
- Anunciar mudanças de erro e o início do estado de carregamento para tecnologias assistivas.
- Não comunicar sucesso, erro ou requisito atendido apenas por cor.
- Ao abrir o login após uma falha de retomada, mover o foco para o título ou para o primeiro campo conforme o padrão de navegação do aplicativo.
- No estado sem conexão antes da renovação, mover o foco para o título **Sem conexão** e manter a ação **Tentar novamente** acessível por teclado e tecnologia assistiva.
- Respeitar o aumento de texto configurado no aparelho sem ocultar mensagens ou ações.
- Usar a autenticação nativa para preservar os recursos de acessibilidade fornecidos pelo sistema operacional.

## 7. Responsividade e comportamento do teclado

- Manter campos, mensagens e ação principal visíveis durante o uso do teclado virtual.
- Permitir rolagem quando o aumento de texto ou o teclado reduzir a área disponível.
- Não truncar as mensagens de validação.
- Preservar a mesma ordem de conteúdo e as mesmas decisões de estado nas plataformas suportadas.

## 8. Referências visuais e componentes

### 8.1 Arquivos de referência

- [Wireframe — Autenticação e Acessos](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=24-68);
- [Design System](https://www.figma.com/design/dVqgoTeS0lT2oHKcSml6cN/DESIGN-SYSTEM?node-id=56-83451).

### 8.2 Frames relacionados

| Estado ou contexto | Referência no Figma |
| --- | --- |
| Login necessário — mobile | [LOGIN - MOBILE](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=58-1230) |
| Login necessário — desktop | [LOGIN - DESKTOP](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=242-1046) |
| Erro de autenticação no login — desktop | [LOGIN ERRO - DESKTOP](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=255-217) |
| Nova senha e requisitos — mobile | [CRIAR NOVA SENHA - MOBILE](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=1218-6010) |
| Validação visual da senha — mobile | [Validação visual da senha](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=1261-104) |
| Redefinição de senha — desktop | [DEFINIR NOVA SENHA - DESKTOP](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=325-339) |

A solicitação de biometria ou PIN é fornecida pelo sistema operacional e, por isso, não possui frame próprio no arquivo do produto. A retomada bem-sucedida também não possui frame, conforme a decisão de restabelecer o acesso sem tela de confirmação adicional.

O arquivo consultado ainda não contém frames específicos para **Retomando acesso**, **Sem conexão antes da renovação**, **Conexão perdida durante a renovação** nem para a orientação neutra de retorno ao login após falha da retomada. O frame **LOGIN ERRO - DESKTOP** registra o padrão visual existente de orientação dentro do card de acesso — título e texto de orientação no agrupamento `Mensagem de erro` —, mas seu conteúdo atual trata de erro de credenciais e não deve ser reutilizado como mensagem da retomada.

### 8.3 Componentes do Design System

| Uso nesta experiência | Componente | Configuração ou observação |
| --- | --- | --- |
| Campo de senha | `Input` | Usar `Size=Large` e `Style=Filled`; alternar entre `State=Default` e `State=Error` conforme a validação. |
| Mensagem de validação associada ao campo | `Input` | Usar a propriedade `Helper Text` e a camada `Error Text` do próprio componente; não há um componente separado para essa mensagem. |
| Ações de entrar, criar ou salvar senha | `Button` | Os frames mobile usam `Size=Large, State=Default, Content=Icons + Text, Style=Filled`; o frame desktop de redefinição usa o tamanho `Giant`. |
| Processamento da retomada | `Loader` | Componente disponível nos tamanhos `Giant`, `Large`, `Medium`, `Small` e `Tiny`; ainda não está aplicado a um frame específico da retomada. |
| Orientação de retorno ao login | `Alert` | Padrão disponível nos estados `Default`, `Success`, `Info`, `Warning` e `Error`, nos estilos `Outline` e `Filled`; a variante e o frame definitivos da retomada ainda precisam ser definidos. |

Os nomes acima correspondem aos componentes publicados no Design System. Propriedades visuais, medidas, cores, tipografia e ícones permanecem definidos no Figma e não são duplicados nesta especificação.

## 9. Critérios de validação

- [ ] O aplicativo não apresenta aviso local de inatividade iminente.
- [ ] O aplicativo não apresenta confirmação de atividade da sessão.
- [ ] O refresh token não é enviado antes do desbloqueio local bem-sucedido.
- [ ] Desbloqueio recusado, desbloqueio cancelado e ausência de biometria ou PIN terminam no login por e-mail e senha.
- [ ] Refresh token expirado, revogado ou inválido termina no login sem mensagem técnica.
- [ ] A ausência de conexão antes da renovação não envia o refresh token e permite tentar novamente a partir do desbloqueio local.
- [ ] A perda de conexão durante a renovação não repete automaticamente o refresh token e direciona ao login.
- [ ] A retomada bem-sucedida restabelece o acesso sem tela de confirmação adicional.
- [ ] Cada requisito ausente da nova senha é informado sem repetir o valor digitado.
- [ ] A mensagem **Sua senha é muito longa.** aparece quando o limite interno é excedido no login, cadastro, alteração e redefinição.
- [ ] Nenhuma camada da interface corta ou trunca a senha.
- [ ] Mensagens e mudanças de estado são comunicadas a tecnologias assistivas.

## 10. Entregáveis relacionados em elaboração

- [Fluxo do Usuário — Retomada de Acesso após Encerramento da Sessão](../userflows/fluxo-de-retomada-de-acesso.md);
- [Conteúdo e Mensagens — Recuperação e Política de Senha](../conteudo-e-mensagens/mensagens-de-recuperacao-e-politica-de-senha.md).

Esses documentos também estão com `status: rascunho` e não são usados como fonte de decisão. As decisões desta especificação permanecem fundamentadas nas referências aprovadas abaixo e nas definições explícitas registradas durante a elaboração da `TASK-UX-009`.

## 11. Referências

- [ADR-005 — Ciclo de vida dos tokens e sessões](../../../docs/02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md), retomada após desbloqueio local e remoção da confirmação de atividade;
- [ADR-006 — Proteção e armazenamento de senhas](../../../docs/02-arquitetura/adrs/ADR-006-protecao-e-armazenamento-de-senhas.md), composição e limite interno da senha;
- [ADR-011 — Validação HTTP 400 segura e estrita](../../../docs/02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md), proibição de devolver valores sensíveis nas mensagens de erro;
- [TASK-UX-009 — Especificar o desbloqueio local e remover o fluxo de confirmação de atividade](../../../docs/09-tasks/ux-ui/task-ux-009-desbloqueio-local-e-remocao-da-confirmacao.md), origem desta especificação;
- [TASK-AUTH-019 — Identificador de dispositivo e desbloqueio local no aplicativo](../../../docs/09-tasks/frontend/task-auth-019-dispositivo-e-desbloqueio-local.md), comportamento esperado do desbloqueio no aplicativo;
- [TASK-AUTH-020 — Remover a confirmação de atividade e aplicar a política de senha na interface](../../../docs/09-tasks/frontend/task-auth-020-remover-confirmacao-e-politica-de-senha-na-interface.md), estados da política de senha e remoção da confirmação.

## 12. Pendências

> **PENDENTE:** criar ou vincular os frames específicos de **Retomando acesso**, **Sem conexão antes da renovação**, **Conexão perdida durante a renovação** e da orientação neutra de retorno ao login após falha da retomada. Os frames de login e senha e os componentes aplicáveis do Design System já estão registrados na seção 8.

> **PENDENTE:** os mapas `Área — UX/UI` e `Módulo — Autenticação e Acessos`, exigidos pelo rodapé documental, não existem nesta branch. Os links foram mantidos para o caminho previsto pelas convenções do vault.

---

**Área:** [UX/UI](../../../docs/00-governanca/areas/area-ux-ui.md) · **Módulo:** [Autenticação e Acessos](../../../docs/00-governanca/areas/modulo-autenticacao-e-acessos.md)
