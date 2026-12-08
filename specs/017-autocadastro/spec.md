# Especificação da funcionalidade: Autocadastro no primeiro acesso

**Branch da spec**: `feat/SPEC-017-autocadastro`

**Tarefa no Suricato**: SPEC-017

**Criada em**: 2026-11-23

**Entrada**: descrição de quem pediu: "Autocadastro no primeiro acesso. Use como base as Tasks TASK-USER-029 (docs/09-tasks/), a referência FEAT-USER-013 e as decisões já registradas no acervo. Descreva só o que ainda falta fazer, sem repetir o que já está entregue."

## Referências do acervo

O comportamento do autocadastro já está descrito e, em boa parte, entregue. Esta spec cobre só o que falta: levar ao aplicativo as telas revisadas na página REVIEW TELAS do Figma e fechar as decisões que ainda estão em aberto.

- [FEAT-USER-013 — Autocadastro no primeiro acesso](../../docs/03-modulos/usuarios/features/feat-user-013-autocadastro-no-primeiro-acesso.md): fluxo, exceções, validações e critérios de aceite do autocadastro (não repetidos aqui).
- [Especificação de UX/UI — Usuários](../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-usuarios.md), seção 8: etapas, campos, mensagens e estados do autocadastro.
- [Fluxo do Usuário — Convite e Primeiro Acesso](../../docs/05-experiencia-do-usuario/userflows/fluxo-de-convite-e-primeiro-acesso.md).
- [Contrato OpenAPI de Usuários](../../docs/04-contratos/openapi/usuarios.openapi.yaml): `getMyProfile`, `completeMyRegistration` e `lookupAddressByPostalCode`. Esta spec não pede mudança de contrato nem de backend.
- [ADR-015](../../docs/02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md) (fotos pelo Serviço de Arquivos), [ADR-023](../../docs/02-arquitetura/adrs/ADR-023-verificacao-de-conteudo-e-antimalware.md) (verificação de conteúdo), [ADR-026](../../docs/02-arquitetura/adrs/ADR-026-convite-e-credencial-temporaria.md) (convite e credencial temporária) e [ADR-027](../../docs/02-arquitetura/adrs/ADR-027-consulta-de-endereco-por-cep-com-viacep.md) (consulta de CEP).
- Já entregue, fora desta spec: [TASK-USER-021](../../docs/09-tasks/backend/task-user-021-perfil-proprio-e-autocadastro.md) (backend do autocadastro) e [TASK-USER-022](../../docs/09-tasks/frontend/task-user-022-autocadastro-na-api-real.md) (autocadastro na API real, com os serviços, o mock de cliente e os componentes que esta spec reaproveita).
- Decisões relacionadas: [TASK-DOC-062](../../docs/09-tasks/documentacao/task-doc-062-formato-e-validacao-de-cnpj-cep-e-telefone.md) (formato do telefone, decidido na DOC-062) e [TASK-DOC-063](../../docs/09-tasks/documentacao/task-doc-063-formatos-de-imagem-aceitos.md) (formatos de imagem).
- Substitui a [TASK-USER-029](../../docs/09-tasks/frontend/task-user-029-atualizar-o-autocadastro-no-primeiro-acesso.md).

### Telas e frames do Figma

Página REVIEW TELAS, [seção USUÁRIOS → Mobile](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-18290) (arquivo WIREFRAME). Os 18 frames foram conferidos no Figma (390 px de largura; o USR 03.16 é um pop-up de 342 px). As propriedades visuais (textos, cores, espaçamentos) vêm dos frames e do Design System, e não são copiadas aqui.

| Frame | Tela ou estado | Estado da tela |
| --- | --- | --- |
| [USR 03.1](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-19013) | Dados pessoais | Inicial / preenchido |
| [USR 03.13](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-21084) | Dados pessoais, mensagens de validação | Erro |
| [USR 03.18](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-22699) | Dados pessoais, nome e sobrenome vazios | Erro |
| [USR 03.14](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-21152) | Dados pessoais, CPF já usado | Erro |
| [USR 03.12](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-21022) | Endereço, consulta do CEP em andamento | Carregamento |
| [USR 03.2](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-19071) | Endereço, CEP encontrado | Preenchido |
| [USR 03.3](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-19317) | Endereço, CEP não encontrado | Aviso / preenchimento manual |
| [USR 03.4](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-19379) | Endereço, CEP inválido | Erro |
| [USR 03.5](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-19535) | Perfil, foto de perfil | Vazio / inicial |
| [USR 03.6](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-19595) | Perfil, foto escolhida | Preenchido |
| [USR 03.7](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-19654) | Perfil, erro na foto | Erro |
| [USR 03.9](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-19778) | Perfil, foto em verificação | Carregamento |
| [USR 03.10](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-21918) | Perfil, foto recusada | Erro |
| [USR 03.8](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-19441) | Revisão | Preenchido / confirmação |
| [USR 03.15](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-21216) | Revisão, enviando | Carregamento |
| [USR 03.11](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-19842) | Falha ao criar conta | Erro / indisponível |
| [USR 03.17](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-21310) | Autocadastro concluído | Sucesso |
| [USR 03.16](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-20993) | Foto recusada (notificação, pop-up) | Aviso |

Componentes do Design System: o indicador de etapas (stepper), campos de texto com máscara e mensagem de erro, botão de ação fixa no rodapé, alerta, pop-up e miniatura de foto, pelos nomes dos componentes já usados nas telas de Usuários.

**Estados que não se aplicam a esta tela:** vazio de lista (não há lista) e sem permissão (a tela exige só autenticação, e o usuário está em cadastro pendente). O estado offline é tratado como "Falha ao criar conta" (USR 03.11) no envio. Os frames não mostram o estado offline nas etapas anteriores ao envio nem o indisponível da consulta de CEP, que cai no preenchimento manual (USR 03.3).

## Esclarecimentos

### Sessão 2026-12-04

Decisões já registradas, aplicadas sem nova pergunta:

- Q: Qual a validação do telefone? → A: só Brasil: DDD + 8 números (fixo) ou DDD + 9 números começando com 9 (celular), guardado só com números; o erro é o padrão de validação, com o campo e o motivo (DOC-062 q4, q5 e q6, Eduardo Kipper, 2026-11-06).
- Q: Quais formatos de foto a tela oferece? → A: os do ADR-015: JPEG, PNG, WebP e HEIC, até 10 MB, com HEIC convertido para JPEG na entrada; os frames passam a seguir o ADR-015, a mesma lista de imagens confirmada no esclarecimento de 2026-12-04 da SPEC-001.

Pergunta desta sessão:

- Q: Quando e onde aparece o aviso de foto recusada depois da conclusão do autocadastro? → A: ao abrir o aplicativo ou voltar a ele, se a foto de perfil foi recusada e o aviso ainda não foi visto, o pop-up USR 03.16 aparece uma vez; não depende das notificações (SPEC-028), e, quando elas existirem, também chega uma notificação.

## Cenários de usuário e testes

### História de usuário 1 - Atualizar as quatro etapas ao desenho revisado (Prioridade: P1)

O funcionário convidado, depois de trocar a senha temporária, vê "Crie sua conta" em quatro etapas (Dados, Endereço, Perfil e Revisão), com "Etapa X de 4", igual aos frames revisados, e conclui o autocadastro com o aplicativo liberado ao final.

**Por que esta prioridade**: é o caminho obrigatório de todo funcionário convidado; enquanto ele não é concluído, o aplicativo não libera nenhuma outra função (FEAT-USER-013).

**Teste independente**: com um usuário em cadastro pendente, percorrer as quatro etapas com dados válidos e sem foto até a tela de conclusão e conferir cada tela contra os frames USR 03.1, 03.2, 03.5, 03.8 e 03.17.

**Cenários de aceite**:

1. **Dado** um usuário em cadastro pendente, **quando** ele abre o autocadastro, **então** vê a etapa Dados com o indicador "Etapa 1 de 4" e os campos nome, sobrenome, telefone e CPF, como no USR 03.1.
2. **Dado** dados pessoais válidos, **quando** ele toca em "Continuar", **então** segue para a etapa Endereço, e a etapa anterior aparece como concluída.
3. **Dado** o usuário na etapa Revisão, **quando** ele toca em "Editar" de um bloco (dados pessoais, endereço ou foto), **então** volta à etapa do bloco com os dados mantidos.
4. **Dado** a revisão com os dados corretos, **quando** ele toca em "Criar conta" e a resposta é de sucesso, **então** vê a tela de conclusão (USR 03.17) com "Ir para o início", e só então o aplicativo libera as demais funções, conforme as permissões.
5. **Dado** a rolagem de uma etapa longa, **quando** a tela rola, **então** a barra de ação fica fixa no rodapé onde o frame a mostra.

---

### História de usuário 2 - Validação dos dados pessoais (Prioridade: P1)

O funcionário vê, junto a cada campo recusado, a mensagem do frame, e um CPF já cadastrado leva a uma saída clara.

**Por que esta prioridade**: sem a validação visível, o funcionário não consegue corrigir o dado e concluir o cadastro.

**Teste independente**: na etapa Dados, enviar campos vazios, telefone sem DDD, CPF inválido e CPF já usado, e conferir contra os frames USR 03.13, 03.14 e 03.18.

**Cenários de aceite**:

1. **Dado** nome e sobrenome vazios, **quando** ele toca em "Continuar", **então** cada campo mostra a mensagem de campo obrigatório, como no USR 03.18, e a etapa não avança.
2. **Dado** um telefone fora da regra, **quando** ele toca em "Continuar", **então** o campo mostra "Informe um telefone com DDD." (USR 03.13).
3. **Dado** um CPF com dígito verificador inválido ou com todos os números iguais, **quando** ele toca em "Continuar", **então** o campo mostra "Informe um CPF válido." (USR 03.13).
4. **Dado** um CPF já usado por outro usuário, **quando** o servidor recusa o autocadastro, **então** a tela leva à etapa Dados e mostra "Este CPF já tem uma conta na rede." com o link "Já tenho conta — Entrar" (USR 03.14).
5. **Dado** que o servidor recusa o envio por validação em campos de mais de uma etapa, **quando** a resposta chega, **então** a tela leva à primeira etapa que tem campo indicado.

---

### História de usuário 3 - Endereço pelo CEP, com preenchimento manual (Prioridade: P1)

O funcionário informa o CEP e o endereço é preenchido; se o CEP não for encontrado ou o serviço de consulta falhar, ele preenche à mão e segue.

**Por que esta prioridade**: o endereço é obrigatório, e a falha da consulta não pode bloquear o cadastro (FEAT-USER-013 e ADR-027).

**Teste independente**: na etapa Endereço, testar um CEP existente, um inexistente, um com formato inválido e a consulta lenta, e conferir contra os frames USR 03.2, 03.3, 03.4 e 03.12.

**Cenários de aceite**:

1. **Dado** um CEP com 8 dígitos, **quando** a consulta está em andamento, **então** o campo mostra "Buscando o endereço…", os demais campos ficam esmaecidos e "Continuar" fica desabilitado (USR 03.12).
2. **Dado** um CEP encontrado, **quando** a consulta termina, **então** rua, bairro e cidade/UF aparecem preenchidos e bloqueados, e número e complemento ficam editáveis (USR 03.2).
3. **Dado** um CEP não encontrado, ou a consulta indisponível ou sem resposta, **quando** a consulta termina, **então** o campo mostra "CEP não encontrado. Preencha o endereço abaixo.", os campos de endereço ficam editáveis e "Continuar" fica habilitado (USR 03.3).
4. **Dado** um CEP em formato inválido, **quando** o usuário o digita, **então** o campo mostra "CEP inválido. Confira os números digitados.", não há consulta e "Continuar" fica desabilitado (USR 03.4).

---

### História de usuário 4 - Foto de perfil opcional e seus estados (Prioridade: P2)

O funcionário escolhe, troca, remove ou pula a foto, e vê o resultado da verificação sem ficar bloqueado.

**Por que esta prioridade**: a foto é opcional; o cadastro conclui sem ela, mas a experiência da verificação assíncrona precisa estar correta.

**Teste independente**: na etapa Perfil, escolher uma foto válida, uma acima de 10 MB e uma recusada na verificação, e conferir contra os frames USR 03.5, 03.6, 03.7, 03.9 e 03.10.

**Cenários de aceite**:

1. **Dado** nenhuma foto escolhida, **quando** a etapa abre, **então** aparecem "Escolher foto", "Continuar" e "Pular por agora" (USR 03.5).
2. **Dado** uma foto escolhida, **quando** a miniatura aparece, **então** o usuário vê nome e tamanho do arquivo e pode "Trocar foto", "Remover" ou "Continuar" (USR 03.6).
3. **Dado** uma foto acima de 10 MB, **quando** ela é escolhida, **então** a tela mostra "O arquivo tem mais de 10 MB. Escolha outra foto.", "Continuar" fica desabilitado e "Pular por agora" segue disponível (USR 03.7).
4. **Dado** uma foto enviada, **quando** a verificação está em andamento, **então** a tela mostra "Foto em verificação. Você já pode continuar." e o usuário pode continuar (USR 03.9).
5. **Dado** uma foto recusada na verificação, **quando** o resultado chega, **então** a tela oferece "Escolher outra foto" e "Continuar sem foto", e o autocadastro pode ser concluído sem ela (USR 03.10).

---

### História de usuário 5 - Revisão, envio e falha ao criar a conta (Prioridade: P1)

O funcionário confere os dados, cria a conta e, se o envio falhar, mantém tudo o que preencheu e tenta de novo.

**Por que esta prioridade**: a falha de conexão não pode fazer o funcionário perder os dados.

**Teste independente**: na Revisão, criar a conta com sucesso, com o servidor indisponível e sem conexão, e conferir contra os frames USR 03.8, 03.11, 03.15 e 03.17.

**Cenários de aceite**:

1. **Dado** a etapa Revisão, **quando** ela abre, **então** mostra os blocos Dados pessoais, Endereço e Foto de perfil, cada um com "Editar" (USR 03.8).
2. **Dado** o envio em andamento, **quando** o usuário toca em "Criar conta", **então** o botão mostra "Criando conta…" e fica bloqueado, e "Voltar" e "Editar" ficam esmaecidos (USR 03.15).
3. **Dado** uma falha de conexão ou serviço indisponível, **quando** o envio falha, **então** o alerta "Não foi possível criar sua conta" aparece, os dados são mantidos, o botão vira "Tentar novamente" e a conta não é mostrada como criada (USR 03.11).
4. **Dado** a resposta de sucesso, **quando** ela chega, **então** a tela de conclusão aparece; antes dela, a ação não aparece como concluída.

---

### História de usuário 6 - Aviso de foto recusada depois da conclusão (Prioridade: P3)

Quando a verificação recusa a foto depois que o funcionário já seguiu em frente, ele é avisado e pode enviar outra.

**Por que esta prioridade**: não impede o cadastro, mas fecha o ciclo da foto em verificação (USR 03.9 promete "avisaremos quando terminar").

**Teste independente**: recusar uma foto depois da conclusão e conferir o pop-up contra o USR 03.16. O aviso aparece ao abrir o aplicativo ou voltar a ele (FR-010).

**Cenários de aceite**:

1. **Dado** uma foto recusada depois da conclusão, **quando** o aviso é exibido, **então** o pop-up "Sua foto foi recusada" mostra "Enviar nova foto", que abre a escolha de foto, e "Agora não", que o fecha (USR 03.16).
2. **Dado** uma foto de perfil recusada depois da conclusão e ainda sem aviso visto, **quando** o usuário abre o aplicativo ou volta a ele, **então** o pop-up do USR 03.16 aparece uma vez e não volta depois de "Agora não" para a mesma foto (FR-010).

---

### Casos de borda

- O aplicativo fecha antes da conclusão: no próximo acesso, volta ao formulário de autocadastro (FEAT-USER-013).
- Falta de permissão de acesso às fotos do aparelho: a tela mostra a orientação para permitir o acesso nas configurações, e o usuário pode pular a foto.
- O usuário volta a uma etapa anterior: os dados já preenchidos são mantidos.
- CEP alterado depois de encontrado: o endereço é consultado de novo e o preenchido é substituído.
- Falha de conexão ou serviço indisponível no envio: dados mantidos e nova tentativa segura (a repetição não duplica o cadastro).
- Mensagem de falta de permissão (se aparecer em qualquer chamada): não mostra o nome técnico da permissão.

## Requisitos

### Requisitos funcionais

- **FR-001**: O aplicativo DEVE mostrar "Crie sua conta" em quatro etapas (Dados, Endereço, Perfil e Revisão), com "Etapa X de 4", conforme os frames USR 03.1, 03.2, 03.5 e 03.8.
- **FR-002**: O aplicativo DEVE mostrar, junto a cada campo recusado, as mensagens dos frames USR 03.13, 03.14 e 03.18, e DEVE levar o usuário à primeira etapa que tem campo indicado quando o servidor recusar o envio.
- **FR-003**: Um CPF já usado DEVE levar à etapa Dados com a mensagem do USR 03.14 e o link "Já tenho conta — Entrar".
- **FR-004**: O aplicativo DEVE mostrar os estados do endereço pelo CEP: consulta em andamento, encontrado, não encontrado com preenchimento manual e inválido, conforme os frames USR 03.12, 03.2, 03.3 e 03.4.
- **FR-005**: A foto de perfil DEVE ser opcional e permitir escolher, trocar, remover e pular, com os estados de erro de tamanho, foto em verificação e foto recusada (USR 03.5, 03.6, 03.7, 03.9 e 03.10), e uma foto recusada NÃO DEVE impedir a conclusão.
- **FR-006**: A revisão DEVE mostrar dados pessoais, endereço e foto, cada bloco com "Editar", o estado de envio ("Criando conta…") e a falha ao criar a conta com os dados mantidos e "Tentar novamente" (USR 03.8, 03.15 e 03.11).
- **FR-007**: A ação DEVE aparecer como concluída só depois da resposta de sucesso; em falha, o aplicativo DEVE informar que ela não foi concluída e permitir repetir.
- **FR-008**: A tela de conclusão DEVE mostrar "Ir para o início" (USR 03.17), e o aplicativo só libera as demais funções depois dela.
- **FR-009**: A mensagem de falta de permissão NÃO DEVE mostrar o nome técnico da permissão.
- **FR-010**: Quando a foto de perfil for recusada depois da conclusão, o aplicativo DEVE mostrar o pop-up do USR 03.16, com "Enviar nova foto" e "Agora não", ao ser aberto ou ao voltar ao primeiro plano, uma única vez por foto recusada; "Agora não" fecha o pop-up, e ele não volta para a mesma foto. O aviso NÃO DEVE depender das notificações do aplicativo; quando elas existirem (SPEC-028), a recusa também gera uma notificação. A situação da foto vem do servidor, e o aplicativo só guarda que o aviso já foi visto.
- **FR-011**: A tela DEVE oferecer os formatos de foto do ADR-015 (JPEG, PNG, WebP e HEIC, até 10 MB, com HEIC convertido para JPEG na entrada), e o servidor valida de novo. Os textos dos frames que dizem "JPG ou PNG de até 10 MB" DEVEM passar a citar essa lista; a UX/UI ajusta os frames.
- **FR-012**: O telefone DEVE ser só do Brasil, com DDD obrigatório: DDD + 8 números (fixo) ou DDD + 9 números começando com 9 (celular), e DEVE ser guardado só com números, sem máscara; a máscara "(12) 34567-8901" é só de exibição. Fora da regra, o campo DEVE mostrar "Informe um telefone com DDD." (USR 03.13), e o servidor DEVE recusar com o erro padrão de validação, com o campo e o motivo (DOC-062 q4, q5 e q6).
- **FR-013**: A barra de ação DEVE ficar fixa no rodapé enquanto a tela rola, onde o frame a mostra, e textos, cores, espaçamentos e componentes DEVEM seguir os frames e o Design System.
- **FR-014**: O aplicativo DEVE reaproveitar os serviços, o mock de cliente e os componentes criados na TASK-USER-022, sem regra de negócio no cliente além da validação de resposta rápida (a regra vale no servidor).

### Entidades principais

- **Autocadastro**: dados pessoais (nome, sobrenome, telefone e CPF), endereço (CEP, rua, bairro, cidade/UF, número e complemento) e foto de perfil opcional, que passam o usuário de cadastro pendente a ativo (definidos na FEAT-USER-013 e no contrato de Usuários; não alterados aqui).
- **Foto de perfil**: arquivo enviado ao Serviço de Arquivos, com situação de verificação (em verificação, aprovada ou recusada).

## Critérios de sucesso

### Resultados mensuráveis

- **SC-001**: Cada um dos 18 frames USR 03.1 a 03.18 tem a tela ou o estado correspondente no aplicativo, conferidos pela UX.
- **SC-002**: Um funcionário conclui o autocadastro com dados válidos e sem foto em até 3 minutos, o tempo anunciado na primeira etapa ("cerca de 3 min").
- **SC-003**: Em 100% dos envios que falham, os dados preenchidos são mantidos e o funcionário repete o envio sem digitar de novo.
- **SC-004**: Em 100% dos casos de campo recusado, o funcionário vê a mensagem do frame junto ao campo, sem avançar com erro.
- **SC-005**: Nenhuma tela mostra o nome técnico de permissão nem de erro ao funcionário.

## Premissas

- O funcionário já concluiu a troca da senha temporária e está em cadastro pendente; o primeiro acesso e a troca de senha estão fora desta spec.
- O backend, o contrato e a consulta de CEP já existem (TASK-USER-021, TASK-USER-016) e não mudam; o e-mail do convite é tratado pelas TASK-AUTH-041 e TASK-AUTH-043.
- O mock de cliente da TASK-USER-022 continua disponível para os estados que o servidor ainda não reproduz.
- Seguem abertas na Especificação de UX/UI — Usuários, e não são decididas aqui: o destino do link "Já tenho conta — Entrar" (o usuário está autenticado com a senha temporária); o rascunho salvo no autocadastro; outro dado obrigatório e o aceite de termo de uso e privacidade (P-03 e P-05 da TASK-DOC-041); e o alinhamento das maiúsculas no texto da etapa. Se alguma dessas decisões mudar uma tela, esta spec é atualizada antes do plano.
- O trabalho é no aplicativo (`apps/mobile/`) e segue o `apps/mobile/AGENTS.md`.
