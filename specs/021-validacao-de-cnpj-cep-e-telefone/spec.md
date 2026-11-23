# Especificação da funcionalidade: Validação de CNPJ, CEP e telefone

**Branch da spec**: `docs/SPEC-021-validacao-de-cnpj-cep-e-telefone`

**Tarefa no Suricato**: SPEC-021 — Validação de CNPJ, CEP e telefone

**Criada em**: 2026-11-23

**Entrada**: descrição de quem pediu: "Validação de CNPJ, CEP e telefone. Use como base as Tasks TASK-ORG-055, TASK-DOC-062 (docs/09-tasks/), a referência FEAT-USER-013 e as decisões já registradas no acervo. Descreva só o que ainda falta fazer, sem repetir o que já está entregue."

**Módulo**: Transversal (Estrutura Organizacional e Usuários). As specs de Propriedades e de Autocadastro usam esta spec e a citam em vez de repetir as regras de formato.

## Referências do acervo

Esta spec descreve só o que falta. O que já está decidido ou entregue fica nos documentos abaixo e não é repetido aqui.

- [FEAT-USER-013 — Autocadastro no primeiro acesso](../../docs/03-modulos/usuarios/features/feat-user-013-autocadastro-no-primeiro-acesso.md): o CEP do autocadastro tem 8 dígitos e o CPF já tem dígito verificador; a validação do telefone está **PENDENTE** nela.
- [ADR-027 — Consulta de endereço por CEP com ViaCEP](../../docs/02-arquitetura/adrs/ADR-027-consulta-de-endereco-por-cep-com-viacep.md): o CEP é aceito com 8 dígitos, com ou sem hífen, e o formato inválido é recusado com HTTP 400 sem consultar o ViaCEP. A consulta de CEP é ajuda ao preenchimento, e não validação de existência.
- [ADR-033 — Consulta de empresa por CNPJ com a BrasilAPI](../../docs/02-arquitetura/adrs/ADR-033-consulta-de-empresa-por-cnpj-com-brasilapi.md): o CNPJ da consulta é aceito com 14 dígitos, com ou sem máscara, e a regra do dígito verificador "é a da TASK-DOC-062 e da TASK-ORG-055", isto é, a que esta spec define.
- [ADR-011 — Validação HTTP 400 segura e estrita](../../docs/02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md): o erro de validação é HTTP 400 com `VALIDATION_ERROR` e identifica o campo sem devolver o valor.
- [Contrato OpenAPI de Estrutura Organizacional](../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml): `PropertyInput`, `PropertyUpdateInput` e `Property` (`document`, `zipCode`, `phone`).
- [Contrato OpenAPI de Usuários](../../docs/04-contratos/openapi/usuarios.openapi.yaml): `completeMyRegistration` e `updateMyProfile` (`phone`, `address.postalCode`), com o telefone marcado como `PENDENTE`.
- [Regras de Negócio — Estrutura Organizacional](../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md), que também contém as `RN-USER`: os identificadores novos seguem os próximos números livres (último hoje: `RN-ORG-203` e `RN-USER-49`).
- [Especificação de UX/UI de Estrutura Organizacional](../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md), seções 5.2 (cadastro de propriedade) e 5.4 (edição), e [Especificação de UX/UI de Usuários](../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-usuarios.md), seção 8 (autocadastro).
- Tasks substituídas por esta spec: [TASK-DOC-062](../../docs/09-tasks/documentacao/task-doc-062-formato-e-validacao-de-cnpj-cep-e-telefone.md) e [TASK-ORG-055](../../docs/09-tasks/backend/task-org-055-validacoes-de-formato-no-backend.md).

### O que falta hoje

- O `org-api` valida o CNPJ só por 14 dígitos, sem dígito verificador, e o aplicativo só conta os dígitos. No aplicativo, o CPF tem dígito verificador e o CNPJ não.
- O `zipCode` e o `phone` da propriedade não têm formato no contrato nem validação no `org-api`.
- O `phone` do usuário não tem validação no `users-api` nem no contrato de Usuários.
- O `postalCode` do endereço do usuário já tem o formato de 8 dígitos no contrato; falta garantir que a mesma regra e o mesmo tratamento valem em todos os pontos de entrada do CEP.
- Não há código de erro registrado para essas validações, nem regra de negócio com identificador para elas.

## Cenários de usuário e testes *(obrigatório)*

### História de usuário 1 - CNPJ da propriedade com dígito verificador válido (Prioridade: P1)

Quem cadastra ou edita uma propriedade informa o CNPJ. O sistema recusa um CNPJ cujo dígito verificador não confere, no aplicativo, para resposta rápida, e no servidor, onde a regra vale (princípio VIII da constituição). Um CNPJ válido segue normalmente para a consulta do nome sugerido (ADR-033) e para o cadastro.

**Por que esta prioridade**: o CNPJ identifica a propriedade e é único. Hoje um CNPJ digitado com um dígito trocado é aceito e grava um cadastro que não corresponde a nenhuma empresa.

**Teste independente**: cadastrar uma propriedade com um CNPJ de 14 dígitos de dígito verificador errado e conferir que é recusado; cadastrar com um CNPJ válido e conferir que é aceito.

**Cenários de aceite**:

1. **Dado** o cadastro de propriedade aberto, **quando** o colaborador informa um CNPJ de 14 dígitos com dígito verificador inválido, **então** o campo é indicado como inválido, o envio fica bloqueado e nenhuma consulta de nome é feita. [NEEDS CLARIFICATION: o CNPJ exige verificação do dígito verificador (PO)? A proposta da TASK-DOC-062 é exigir, o que também recusa o CNPJ de 14 dígitos iguais; este cenário, o FR-001 e o FR-003 dependem da resposta.]
2. **Dado** um CNPJ com dígito verificador inválido enviado direto ao servidor no cadastro ou na edição, **quando** o servidor valida, **então** responde HTTP 400 com o campo identificado, sem devolver o valor informado.
3. **Dado** um CNPJ válido, com ou sem máscara, **quando** o colaborador conclui o cadastro, **então** a propriedade é gravada com o CNPJ só com os 14 dígitos.
4. **Dado** um CNPJ válido já cadastrado em outra propriedade, **quando** o colaborador conclui o cadastro, **então** continua valendo o comportamento atual de CNPJ duplicado (`PROPERTY_ALREADY_EXISTS`), que esta spec não altera.

---

### História de usuário 2 - Telefone com formato definido (Prioridade: P1)

O telefone da propriedade e o telefone do usuário (autocadastro e perfil) passam a ter um formato único. Hoje o telefone do usuário aceita qualquer texto não vazio, e o da propriedade aceita qualquer texto. O formato é o mesmo no aplicativo e no servidor.

**Por que esta prioridade**: o telefone é obrigatório no autocadastro, e a TASK-USER-029 do aplicativo depende desta regra para fechar o critério de telefone. Sem ela, o autocadastro grava telefones inutilizáveis.

**Teste independente**: enviar telefones válidos e inválidos no autocadastro e no cadastro de propriedade e conferir que só os válidos são aceitos, com a mesma regra nos dois lugares.

**Cenários de aceite**:

1. **Dado** o formulário de autocadastro ou o cadastro de propriedade, **quando** o telefone é informado fora do formato definido, **então** o campo é indicado (no autocadastro, com "Informe um telefone com DDD.", conforme USR 03.13) e o envio fica bloqueado.
2. **Dado** um telefone fora do formato enviado direto ao servidor, **quando** o servidor valida, **então** responde HTTP 400 com o campo identificado, sem devolver o valor.
3. **Dado** um telefone válido, com ou sem máscara, **quando** o cadastro é concluído, **então** o telefone é gravado na forma normalizada definida. [NEEDS CLARIFICATION: qual é o formato do telefone (PO)? A proposta da TASK-DOC-062 é DDD seguido de 8 ou 9 dígitos, só com dígitos. Falta decidir se o fixo (8 dígitos) é aceito além do celular, se vale o código do país (+55) e qual é a forma gravada: os contratos divergem hoje, com `+5541999998888` no exemplo do contrato de Usuários e `41999990001` no de Estrutura Organizacional.]
4. **Dado** o telefone opcional da propriedade, **quando** é deixado em branco, **então** o cadastro segue sem erro; o formato só se aplica quando há valor.
5. **Dado** o perfil do usuário, **quando** o usuário altera o telefone, **então** vale a mesma regra do autocadastro.

---

### História de usuário 3 - CEP com o mesmo formato em todos os pontos de entrada (Prioridade: P2)

O CEP da propriedade (cadastro e edição) e o CEP do endereço do usuário (autocadastro e perfil) são aceitos com 8 dígitos, com ou sem hífen, e gravados só com os dígitos. CEP fora do formato é recusado sem consultar o ViaCEP, como já decidido no ADR-027.

**Por que esta prioridade**: a regra do CEP já está decidida e já vale no autocadastro; falta estendê-la à propriedade, que hoje não tem formato no contrato nem no servidor. O risco é menor que o das outras duas.

**Teste independente**: enviar CEP de 7 dígitos, de 9 dígitos, com letras e válido à propriedade e ao usuário e conferir a recusa ou a aceitação.

**Cenários de aceite**:

1. **Dado** o cadastro ou a edição de propriedade, **quando** o CEP não tem 8 dígitos (ignorando o hífen), **então** o campo é indicado e o envio fica bloqueado.
2. **Dado** o endereço do usuário no autocadastro ou no perfil, **quando** o CEP não tem 8 dígitos, **então** o campo é indicado (USR 03.4), sem consulta ao ViaCEP.
3. **Dado** um CEP fora do formato enviado direto ao servidor da propriedade ou do usuário, **quando** o servidor valida, **então** responde HTTP 400 com o campo identificado.
4. **Dado** um CEP válido, com ou sem hífen, **quando** o cadastro é concluído, **então** é gravado só com os 8 dígitos.
5. **Dado** um CEP de formato válido que o ViaCEP não encontra, **quando** o colaborador preenche o endereço manualmente, **então** o CEP é aceito, porque a consulta é ajuda e não validação de existência (ADR-027).

---

### História de usuário 4 - Regras e erros registrados no acervo e nos contratos (Prioridade: P2)

As três regras de formato viram regras de negócio com identificador, e cada validação tem o padrão do campo e o código de erro registrados nos contratos, para que o servidor e o aplicativo validem da mesma forma. O contrato é alterado no PR da spec e do plano, antes do código (princípio II da constituição).

**Por que esta prioridade**: sem o registro no contrato, o aplicativo e o servidor voltam a divergir, e a revisão cruzada não tem o que conferir.

**Teste independente**: conferir que cada regra tem identificador, quem decidiu e a data, e que o contrato traz o padrão e o código de erro de cada campo, sem `PENDENTE` no telefone do contrato de Usuários.

**Cenários de aceite**:

1. **Dado** as regras decididas, **quando** o acervo é atualizado, **então** o CNPJ, o CEP e o telefone têm regra de negócio com identificador novo, com quem decidiu e a data.
2. **Dado** o contrato de Estrutura Organizacional, **quando** atualizado, **então** `document`, `zipCode` e `phone` de `PropertyInput` e `PropertyUpdateInput` trazem o padrão e o erro de cada validação.
3. **Dado** o contrato de Usuários, **quando** atualizado, **então** `phone` de `completeMyRegistration` e de `updateMyProfile` traz o padrão e o erro, e a pendência de telefone sai.

---

### Estados das telas

Esta funcionalidade não cria tela. Ela define as validações de campos de telas que já existem e são especificadas pelas specs de Propriedades e de Autocadastro; o que muda nelas é o campo recusado e a mensagem. Os estados que se aplicam, com o frame de cada um no Figma (arquivo WIREFRAME, página REVIEW TELAS):

| Tela | Estado | Comportamento | Frame |
| --- | --- | --- | --- |
| Cadastro de propriedade, Dados básicos (CNPJ) | Preenchido e erro | CNPJ inválido indicado no campo, envio bloqueado | [PROP 02.1](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-7689), [PROP 02.5 · Erros de validação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2238-1435) |
| Cadastro de propriedade, Endereço (CEP) | Preenchido e erro | CEP fora do formato indicado, sem consulta de endereço | [PROP 02.2](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2013-15811) |
| Cadastro de propriedade, Contato (telefone) | Preenchido e erro | Telefone fora do formato indicado; campo opcional vazio é aceito | [PROP 02.3](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2013-15951) |
| Edição de propriedade | Preenchido e erro | Mesmas validações do cadastro, nas seções Dados gerais, Endereço e Contato | [PROP 04.1](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-7623), [PROP 04.2](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2013-15749), [PROP 04.3](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2013-15889) |
| Autocadastro, Dados (telefone) | Preenchido e erro | "Informe um telefone com DDD." junto ao campo | [USR 03.1](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2153-1118), [USR 03.13](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2329-2584) |
| Autocadastro, Endereço (CEP) | Erro | CEP inválido indicado, sem consulta ao ViaCEP | [USR 03.4](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2298-2696) |
| Qualquer das telas acima | Carregamento (enviando) | Envio bloqueado e botão em "Enviando…" enquanto o servidor valida | [PROP 02.6](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2238-1529), [USR 03.15](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2329-2788) |
| Qualquer das telas acima | Offline | A validação de formato no aparelho continua funcionando; a recusa do servidor só ocorre ao enviar | Sem frame próprio; segue o que as specs das telas definem |

Os estados inicial, vazio, sucesso, indisponível, sem permissão e confirmação não se aplicam a esta funcionalidade, porque ela só define a validação de campos. O texto das mensagens de CNPJ inválido, CEP inválido e telefone inválido na propriedade é da UX/UI, que o define nas specs de Propriedades e de Autocadastro; o autocadastro já tem "Informe um telefone com DDD." no USR 03.13. As telas de propriedade (PROP 02.2 e PROP 04.2) ainda serão redesenhadas com os campos de endereço separados (decisão DOC-058), e a validação do CEP vale para elas como está aqui.

### Casos de borda

- CNPJ, CEP ou telefone digitados com máscara, espaços ou pontuação: o sistema aceita a máscara e normaliza para só dígitos antes de validar e gravar.
- CNPJ com menos ou mais de 14 dígitos, ou com letras: recusado como fora do formato.
- CEP "00000000": tem formato válido; a existência não é verificada pela validação (ADR-027).
- Campo opcional em branco (telefone da propriedade): não é validado.
- Edição parcial de propriedade ou de perfil: só os campos enviados são validados; um campo não enviado mantém o valor atual.
- Registros já gravados que não atendem às novas regras: [NEEDS CLARIFICATION: o que fazer com propriedades e usuários já gravados com CNPJ de dígito verificador inválido, telefone fora do formato ou CEP sem formato? Opções a decidir: não alterar os dados gravados e aplicar a regra só quando o campo for enviado de novo, ou exigir a correção na próxima edição.]
- A resposta de erro identifica o campo recusado e nunca devolve o valor informado (ADR-011), para não expor CNPJ nem telefone em log ou mensagem.

## Requisitos *(obrigatório)*

### Requisitos funcionais

- **FR-001**: O sistema DEVE recusar o CNPJ da propriedade, no cadastro e na edição, quando o dígito verificador não confere, com HTTP 400, sujeito à confirmação do PO sobre a exigência do dígito verificador (cenário 1 da história 1).
- **FR-002**: O sistema DEVE aceitar o CNPJ com ou sem máscara e gravá-lo só com os 14 dígitos.
- **FR-003**: O sistema DEVE validar o CNPJ pela mesma regra na consulta de empresa por CNPJ (ADR-033), recusando o CNPJ inválido sem chamar o provedor externo.
- **FR-004**: O sistema DEVE aceitar o CEP da propriedade e o CEP do endereço do usuário com 8 dígitos, com ou sem hífen, gravá-lo só com os dígitos e recusar o formato inválido com HTTP 400, sem consultar o ViaCEP.
- **FR-005**: O sistema DEVE validar o telefone da propriedade (quando informado) e o telefone do usuário, no autocadastro e no perfil, pelo formato a definir (cenário 3 da história 2), com HTTP 400 quando estiver fora dele.
- **FR-006**: O sistema DEVE aplicar a mesma regra de cada campo no Serviço de Estrutura Organizacional e no Serviço de Usuários; o aplicativo DEVE aplicá-la no aparelho apenas para resposta rápida, valendo sempre a do servidor.
- **FR-007**: A resposta de erro DEVE identificar o campo recusado e NÃO DEVE devolver o valor informado (ADR-011).
- **FR-008**: As regras de CNPJ, CEP e telefone DEVEM ser registradas como regras de negócio com identificador novo, com quem decidiu e a data, e nos schemas dos contratos de Estrutura Organizacional e de Usuários, com o padrão de cada campo e o código de erro de cada validação, no PR da spec e do plano.
- **FR-009**: A validação NÃO DEVE verificar a existência do CNPJ ou do CEP em provedor externo; a consulta externa é ajuda ao preenchimento (ADR-027 e ADR-033).
- **FR-010**: O sistema DEVE tratar os registros já gravados que não atendem às regras conforme a decisão pendente de "Casos de borda".
- **FR-011**: Cada validação DEVE ter teste automatizado com casos válidos e inválidos no serviço que a executa, e teste de contrato nas operações afetadas (`createProperty`, `updateProperty`, `lookupCompanyByDocument`, `completeMyRegistration`, `updateMyProfile`), uma verificação por cenário de aceite.

### Entidades principais

- **Propriedade**: CNPJ (único), CEP e telefone (opcional), que passam a ter formato validado.
- **Usuário**: telefone (obrigatório no autocadastro) e CEP do endereço, com formato validado.
- **Regra de formato**: definição de um campo (quantidade de dígitos, dígito verificador, normalização) e do código de erro associado, registrada como regra de negócio e no contrato.

## Critérios de sucesso *(obrigatório)*

### Resultados mensuráveis

- **SC-001**: 100% dos CNPJ com dígito verificador inválido são recusados no cadastro e na edição de propriedade, e 100% dos válidos, com ou sem máscara, são aceitos (sujeito à confirmação do PO).
- **SC-002**: 100% dos CEP e telefones fora do formato definido são recusados em todos os pontos de entrada (propriedade e usuário), e 100% dos válidos são aceitos.
- **SC-003**: Em todos os campos validados, o colaborador vê o campo inválido indicado antes de enviar, sem esperar a resposta do servidor.
- **SC-004**: Nenhuma resposta de erro de validação contém o valor informado de CNPJ, CEP ou telefone.
- **SC-005**: O mesmo valor recebe o mesmo resultado (aceito ou recusado) no aplicativo, no Serviço de Estrutura Organizacional e no Serviço de Usuários.
- **SC-006**: Os contratos não têm mais `PENDENTE` na validação de telefone, e cada regra tem identificador, responsável pela decisão e data.

## Premissas

- O CPF não faz parte desta spec: o dígito verificador do CPF já está entregue (FEAT-USER-013).
- O formato do CEP (8 dígitos) já está decidido no ADR-027 e é estendido à propriedade; são propostas, e não decisões, o dígito verificador do CNPJ e o formato do telefone, que dependem do PO.
- O código de erro de cada validação é decisão do Tech Lead e é fechado no plano; por padrão segue o ADR-011 (`VALIDATION_ERROR` com `details.field`), salvo código próprio justificado.
- O endereço estruturado da propriedade (TASK-ORG-051) e a consulta de CNPJ (TASK-ORG-054) ficam fora desta spec; ela só define a regra de formato que elas usam.
- As telas e os fluxos de propriedade e de autocadastro são das specs de Propriedades e de Autocadastro; aqui só se define a validação dos campos.
- O telefone da propriedade continua opcional, e o do autocadastro continua obrigatório.
- Depende do Serviço de Estrutura Organizacional e do Serviço de Usuários existentes, e destrava o critério de telefone da TASK-USER-029.
