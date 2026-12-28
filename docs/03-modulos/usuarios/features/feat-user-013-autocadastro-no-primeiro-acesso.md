---
tipo: feature
status: aprovado
identificador: FEAT-USER-013
modulo: usuarios
area: produto
atualizado_em: 2026-12-13
tags:
  - tipo/feature
  - status/aprovado
  - modulo/usuarios
  - area/produto
---

# FEAT-USER-013 — Autocadastro no primeiro acesso

## Objetivo

Permitir que o próprio funcionário informe os dados pessoais essenciais logo depois do primeiro acesso, sem participação do RH, mantendo o cadastro simples. Os dados informados valem direto, sem aprovação.

## Atores

- Funcionário convidado, que preenche os próprios dados.
- Serviço de Arquivos, que verifica e guarda a foto de perfil, conforme o [ADR-015](../../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md) e o [ADR-023](../../../02-arquitetura/adrs/ADR-023-verificacao-de-conteudo-e-antimalware.md).
- ViaCEP, consultado pelo Serviço de Usuários para preencher o endereço, conforme o [ADR-027](../../../02-arquitetura/adrs/ADR-027-consulta-de-endereco-por-cep-com-viacep.md).

## Pré-condições

- O funcionário concluiu a troca de senha do primeiro acesso, conforme a [FEAT-AUTH-009 — Primeiro acesso com senha temporária](../../autenticacao-e-acessos/features/feat-auth-009-primeiro-acesso-com-senha-temporaria.md).
- O usuário está na situação cadastro pendente.

## Fluxo principal

1. O aplicativo abre o formulário de autocadastro. Enquanto ele não for concluído, nenhuma outra função do aplicativo fica disponível.
2. O funcionário informa nome, sobrenome, CPF e telefone.
3. O funcionário informa o CEP, e o sistema preenche logradouro, bairro, cidade e UF.
4. O funcionário confere o endereço e, se quiser, informa número e complemento.
5. O funcionário pode enviar uma foto de perfil.
6. O funcionário conclui o autocadastro.
7. O sistema valida os dados, grava o cadastro e passa o usuário à situação **ativo**.
8. O aplicativo libera as demais funções, conforme as permissões do usuário.
9. O autocadastro fica registrado no histórico do usuário.

Outros dados, como a data de nascimento, não são pedidos aqui. Eles são opcionais e podem ser preenchidos depois no perfil, conforme a [FEAT-USER-014 — Dados do próprio perfil](feat-user-014-dados-do-proprio-perfil.md).

## Fluxos alternativos e exceções

| Situação | Resultado esperado |
| --- | --- |
| CEP não encontrado | O sistema informa que o endereço não foi encontrado, e o funcionário preenche logradouro, bairro, cidade e UF manualmente |
| ViaCEP indisponível ou sem resposta no tempo limite | O funcionário preenche o endereço manualmente, sem bloquear o autocadastro, conforme o ADR-027 |
| CEP em formato inválido | O campo é indicado, sem consulta ao ViaCEP |
| CPF com dígito verificador inválido ou com todos os números iguais | O autocadastro não é concluído, e o campo é indicado |
| CPF já usado por outro usuário | O autocadastro não é concluído, e a mensagem informa que o CPF já está cadastrado, sem dizer a quem ele pertence nem a situação dessa pessoa |
| 5 recusas por CPF já usado em 24 horas | O autocadastro do funcionário é recusado com qualquer CPF, sem consultar o CPF, até completar 24 horas da primeira recusa contada, e cada recusa fica na auditoria sem o CPF ([ADR-057 — CPF já em uso no autocadastro e limite de tentativas](../../../02-arquitetura/adrs/ADR-057-cpf-ja-em-uso-e-limite-de-tentativas.md)) |
| Campo obrigatório ausente | O autocadastro não é concluído, e o campo ausente é indicado |
| Foto recusada na verificação de conteúdo | A foto não é gravada, o funcionário é informado e pode concluir o autocadastro sem foto |
| O aplicativo fecha antes da conclusão | No próximo acesso, o aplicativo volta ao formulário de autocadastro |

## Regras relacionadas

| Regra | Aplicação nesta feature |
| --- | --- |
| ADR-015 | A foto de perfil é enviada ao Serviço de Arquivos, e o cadastro guarda só a referência ao arquivo |
| ADR-023 | A foto passa pela verificação de conteúdo antes de ser usada |
| ADR-026 | A situação cadastro pendente permite o login; o autocadastro leva o usuário à situação ativo |
| ADR-027 | Endereço preenchido pelo CEP, com preenchimento manual em caso de falha |
| ADR-057 | Limite de 5 recusas por CPF já usado em 24 horas, por funcionário |

## Estados e validações

| Campo | Obrigatoriedade | Validação |
| --- | --- | --- |
| Nome | Obrigatório | Não vazio |
| Sobrenome | Obrigatório | Não vazio |
| CPF | Obrigatório | 11 dígitos, dígito verificador válido, não composto de números iguais e único entre os usuários |
| Telefone | Obrigatório | Só do Brasil, com DDD: DDD + 8 números (fixo) ou DDD + 9 números começando com 9 (celular), guardado só com números (DOC-062 q4 a q6) |
| CEP | Obrigatório | 8 dígitos |
| Logradouro, bairro, cidade e UF | Obrigatórios | Preenchidos pelo CEP ou manualmente |
| Número | Opcional | — |
| Complemento | Opcional | — |
| Foto de perfil | Opcional | Aprovada na verificação de conteúdo |

| Elemento | Comportamento |
| --- | --- |
| Foto de perfil | Verificada e guardada pelo Serviço de Arquivos, mas não aparece em pastas nem em listagens de arquivos |
| CPF e endereço | Vistos só pelo próprio usuário e por quem tem uma permissão específica de dados pessoais, conforme a decisão do Tech Lead de 2026-10-06 |
| Situação do usuário | Cadastro pendente até a conclusão; ativo depois dela |

## Critérios de aceite

- [ ] Enquanto o autocadastro não é concluído, o aplicativo não libera nenhuma outra função.
- [ ] O autocadastro com nome, sobrenome, CPF, telefone e CEP válidos, sem foto, é concluído e leva o usuário à situação ativo.
- [ ] Um CEP válido preenche logradouro, bairro, cidade e UF.
- [ ] Com o CEP não encontrado ou o ViaCEP indisponível, o funcionário consegue preencher o endereço manualmente e concluir o autocadastro.
- [ ] Número e complemento podem ficar vazios.
- [ ] Um CPF com dígito verificador inválido é recusado.
- [ ] Um CPF já usado por outro usuário é recusado.
- [ ] Uma foto recusada na verificação não impede a conclusão do autocadastro.
- [ ] A foto de perfil não aparece nas pastas nem nas listagens do Serviço de Arquivos.
- [ ] O autocadastro fica registrado no histórico, com responsável e data.

## Referências

- [ADR-027 — Consulta de endereço por CEP com ViaCEP](../../../02-arquitetura/adrs/ADR-027-consulta-de-endereco-por-cep-com-viacep.md) (status: Proposto)
- [ADR-026 — Convite e credencial temporária](../../../02-arquitetura/adrs/ADR-026-convite-e-credencial-temporaria.md) (status: Proposto)
- [ADR-015 — Fotos pelo Serviço de Arquivos](../../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md)
- [ADR-023 — Verificação de conteúdo e antimalware dos arquivos](../../../02-arquitetura/adrs/ADR-023-verificacao-de-conteudo-e-antimalware.md)
- [FEAT-USER-012 — Convite de funcionário](feat-user-012-convite-de-funcionario.md)
- [TASK-DOC-041 — Atualizar o acervo para o cadastro de funcionários por convite](../../../09-tasks/documentacao/task-doc-041-atualizar-acervo-para-cadastro-por-convite.md), decisões P-03, P-04 e P-05

## Pendências

Não há outro dado obrigatório além de nome, sobrenome, CPF, telefone e endereço, nem aceite de termo de uso e privacidade no MVP (DEC-074 q3, que responde às pendências P-03 e P-05 da TASK-DOC-041).

> **PENDENTE:** definir o nome da permissão específica que permite ver CPF e endereço de outros usuários, no contrato de Usuários.
