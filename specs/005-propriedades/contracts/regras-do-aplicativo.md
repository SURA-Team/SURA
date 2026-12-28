# Regras do aplicativo: endereço, "Ver alterações" e bloqueio da inativação

**Spec**: [../spec.md](../spec.md) | **Plano**: [../plan.md](../plan.md) | **Data**: 2026-12-02

Regras de comportamento do aplicativo que não cabem no contrato HTTP, com casos de teste. O contrato oficial continua sendo o [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml); este arquivo não o substitui (princípio II da constituição). As decisões estão na [pesquisa](../research.md).

## 1. Endereço na edição

Pesquisa, D7. `compor` é `composeAddressLine`, e `separar` é `splitAddressLine`, em `apps/mobile/src/features/properties/property-form-model.js`.

**Regra**: o `addressLine` gravado é separado nos quatro campos só quando as duas condições valem:

1. `separar` reconhece o formato, com as verificações que já tem: logradouro presente e, como o Número é opcional (FR-011, `RN-ORG-198`), número presente ou, sem número, o separador " — " do bairro; sem travessão ou hífen solto no logradouro ou no número, sem travessão no complemento e sem parte vazia. O caso de reserva de hoje, que põe o texto inteiro em Logradouro, deixa de existir: `separar` passa a indicar que não reconheceu o formato;
2. `compor(separar(texto)) === texto`, o que recusa, por exemplo, espaços a mais.

Fora disso, os quatro campos ficam vazios e o texto aparece como referência.

| `addressLine` gravado | Logradouro | Número | Complemento | Bairro | Referência visível |
| --- | --- | --- | --- | --- | --- |
| `Avenida Central, 120 — Centro` | Avenida Central | 120 | (vazio) | Centro | não |
| `Rua das Flores, 45, Sala 2 — Batel` | Rua das Flores | 45 | Sala 2 | Batel | não |
| `Rodovia BR-277, km 10, Galpão 3, Fundos — Distrito Industrial` | Rodovia BR-277 | km 10 | Galpão 3, Fundos | Distrito Industrial | não |
| `Avenida Central, 120` | Avenida Central | 120 | (vazio) | (vazio) | não |
| `Rua XV de Novembro — Centro` (sem número) | Rua XV de Novembro | (vazio) | (vazio) | Centro | não |
| `Rodovia BR-101 km 20` (sem vírgula nem bairro) | (vazio) | (vazio) | (vazio) | (vazio) | sim: sem número nem bairro, não dá para saber onde termina o logradouro |
| `Rua XV de Novembro 300 - Centro` (sem vírgula) | (vazio) | (vazio) | (vazio) | (vazio) | sim: sem número separado |
| `R. Bento Viana, 1250 – Batel` (travessão curto) | (vazio) | (vazio) | (vazio) | (vazio) | sim: travessão solto no número |
| `Rua A,  10 — Centro` (dois espaços) | (vazio) | (vazio) | (vazio) | (vazio) | sim: não volta ao mesmo texto |
| (vazio) | (vazio) | (vazio) | (vazio) | (vazio) | não |

**Salvar**:

| Situação | `addressLine` enviado | Logradouro obrigatório? |
| --- | --- | --- |
| Seção Endereço salva com alteração | `compor(campos)` | sim (FR-011) |
| Seção Endereço salva sem alteração | o lido | não |
| Outra seção salva (Dados gerais, Contato ou Foto) | o lido | não |

Abrir a seção Endereço não consulta o CEP; só alterar o CEP consulta (FR-013).

## 2. "Ver alterações"

Pesquisa, D10. Três versões: **aberta** (a carregada ao abrir a edição), **atual** (a lida de novo depois do HTTP 412) e **rascunho** (os valores do formulário).

**Campos comparados**, na ordem da tela: Nome, CNPJ, CEP, Estado, Cidade, Endereço (`addressLine`), Responsável, Telefone, E-mail, Observações, Foto e Descrição da foto. A situação não entra, porque a edição não a muda. Campo ausente e campo vazio contam como iguais.

**Valores mostrados**:

| Campo | Anterior e novo |
| --- | --- |
| CNPJ, CEP e Telefone | com a máscara da tela |
| Estado | o rótulo de `states`, como "PR — Paraná" |
| Responsável | `managerName` da versão; sem nome, "Responsável alterado" |
| Foto | "Foto alterada", sem valores |
| Valor vazio | "(vazio)", texto provisório |
| Demais | o texto gravado |

**Escolhas**:

| Escolha | Formulário resultante | `ETag` do próximo envio |
| --- | --- | --- |
| Descartar minhas alterações | a versão atual | o da versão atual |
| Revisar sobre a versão atual | a versão atual, com os campos que o rascunho mudou em relação à versão aberta | o da versão atual |

**Casos de teste**:

| Aberta | Atual | Rascunho | "Ver alterações" mostra | Revisar resulta em |
| --- | --- | --- | --- | --- |
| telefone `41999990001` | telefone `41988880002` | e-mail `a@x.com` (era vazio) | Telefone: (41) 99999-0001 → (41) 98888-0002 | telefone `41988880002`, e-mail `a@x.com` |
| nome "Sede" | nome "Sede Curitiba" | nome "Sede CWB" | Nome: Sede → Sede Curitiba | nome "Sede CWB" (o rascunho prevalece; quem edita confere antes de salvar) |
| igual | igual, só a versão subiu | qualquer | nenhum campo; aviso de que a tela mostra a versão atual | o rascunho sobre a versão atual |

Os textos de "Ver alterações", das escolhas e do valor vazio são provisórios até a UX/UI defini-los (FR-021). A SPEC-012 acrescenta quem alterou e quando, sem mudar esta comparação.

## 3. Bloqueio da inativação

Pesquisa, D9. Erro 409 `PROPERTY_HAS_LINKED_USERS` de `inactivateProperty`.

| `details` do erro | O pop-up (PROP 03.2) mostra |
| --- | --- |
| `{ linkedUsersCount: 3, effects: { pendingInvitationsCount: 2 } }` | 3 usuários a transferir ou inativar e, separados, 2 convites pendentes que seriam cancelados |
| `{ linkedUsersCount: 1, effects: { pendingInvitationsCount: 0 } }` | 1 usuário; a linha de convites com zero segue o texto do frame |
| `{ linkedUsersCount: 5 }` (sem `effects`) | 5 usuários, sem a linha de convites |

Ações: "Ver colaboradores" abre `/users?propertyId=<id da propriedade>`, com o filtro de propriedade já aplicado; "Entendi" fecha. O texto de cada linha é o do frame PROP 03.2.
