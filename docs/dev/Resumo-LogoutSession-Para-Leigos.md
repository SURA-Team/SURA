# Logout e Invalidação de Sessão - Explicação para Leigos

## O que foi desenvolvido

Foi criada a base da funcionalidade de **logout** do sistema S.U.R.A.

Em termos simples: quando uma pessoa sai do sistema, o sistema precisa garantir que a sessão dela seja encerrada de verdade. Isso significa que o token usado para renovar o acesso não pode continuar funcionando depois do logout.

Essa funcionalidade é importante porque evita situações como:

- o usuário clicar em "sair", mas ainda ser possível renovar a sessão;
- um token antigo continuar válido depois do logout;
- não existir registro de auditoria dizendo que aquela sessão foi encerrada.

## O que é uma sessão

Uma sessão é como uma "entrada ativa" do usuário no sistema.

Quando alguém faz login, o sistema cria tokens para representar aquele acesso. Um desses tokens é o **refresh token**, que serve para renovar a sessão sem o usuário precisar digitar e-mail e senha toda hora.

O problema é: se o usuário faz logout, esse refresh token precisa ser invalidado. Caso contrário, ele poderia continuar sendo usado para gerar novos acessos.

## O que é um refresh token

O refresh token é um tipo de chave temporária.

Ele não é o token usado diretamente para acessar as telas ou APIs a cada requisição. Ele serve para pedir novos tokens de acesso quando o token principal expira.

No projeto S.U.R.A., a regra é:

- o access token dura 15 minutos;
- o refresh token dura 1 hora;
- ao fazer logout, o refresh token deve parar de funcionar permanentemente.

## Importante sobre os tokens

A parte real de geração e validação de refresh tokens ainda está sendo feita por outro desenvolvedor.

Por isso, nesta etapa, a validação do token foi deixada como **mock temporário**.

Mock é uma simulação. Ele permite desenvolver e testar o logout agora, mesmo sem a implementação real dos tokens pronta.

Quando a parte real dos tokens estiver pronta, o mock será substituído pela validação JWT verdadeira.

## Parte 2 - Ports

Foram criadas interfaces, também chamadas de **ports**.

Pense nelas como contratos. Elas dizem o que o sistema precisa conseguir fazer, mas ainda não dizem exatamente como isso será feito.

Foram criados dois contratos principais:

## RefreshTokenRepositoryPort

Esse contrato define como o sistema vai lidar com as sessões de refresh token.

Ele permite:

- salvar uma sessão;
- buscar uma sessão pelo hash do refresh token;
- buscar uma sessão pelo ID da sessão;
- revogar uma sessão.

Um ponto importante: o sistema não trabalha com o refresh token puro salvo em banco. Ele trabalha com o **hash** do token.

Isso é mais seguro, porque evita armazenar uma chave sensível em texto puro.

## AuditEventPort

Esse contrato define como o sistema vai registrar eventos de auditoria.

Neste caso, o evento principal é:

- usuário fez logout;
- sessão foi encerrada;
- horário do logout;
- dados úteis, como IP e navegador, quando disponíveis.

## Parte 3 - Infraestrutura

Depois dos contratos, foram criadas implementações simples para desenvolvimento e testes.

## MemoryRefreshTokenRepository

Foi criado um repositório em memória.

Isso significa que ele guarda as sessões apenas enquanto o programa está rodando. Ele não grava em banco de dados ainda.

Ele serve para:

- testar o comportamento;
- permitir que a funcionalidade funcione localmente;
- deixar o sistema pronto para trocar por banco de dados no futuro.

Esse repositório consegue:

- guardar uma sessão;
- encontrar uma sessão pelo ID;
- encontrar uma sessão pelo hash do refresh token;
- marcar uma sessão como revogada.

Quando uma sessão é revogada, ela recebe:

- status de revogada;
- data e hora em que foi encerrada.

## LoggingAuditService

Foi criado um serviço de auditoria usando logs.

Quando o logout acontece, ele registra um evento chamado `auth.logout`.

Esse evento contém informações como:

- tipo do evento;
- ID do usuário;
- ID da sessão;
- data e hora;
- metadados, como IP e user-agent.

Ele não registra o refresh token bruto, para não expor dado sensível.

## Parte 4 - LogoutService

Foi criado o caso de uso principal do logout.

Esse serviço é quem coordena o processo de logout.

O fluxo é:

1. recebe o refresh token;
2. verifica se o token não está vazio;
3. valida o token usando um mock temporário;
4. gera um hash do refresh token;
5. procura a sessão correspondente;
6. confere se a sessão encontrada combina com o usuário e a sessão do token;
7. verifica se a sessão ainda é válida;
8. revoga a sessão;
9. registra auditoria;
10. retorna resposta de sucesso.

Se qualquer etapa falhar, o sistema retorna uma resposta padronizada de erro.

## Resposta de sucesso

Quando o logout funciona, o sistema retorna algo equivalente a:

```json
{
  "success": true,
  "data": {
    "message": "Logout realizado com sucesso."
  }
}
```

## Resposta de erro

Quando o logout falha, o sistema retorna algo equivalente a:

```json
{
  "success": false,
  "error": {
    "code": "LOGOUT_FAILED",
    "message": "Nao foi possivel encerrar a sessao com o token informado.",
    "details": {}
  }
}
```

## Parte 5 - API

Foi criada a rota HTTP de logout.

A rota é:

```text
POST /auth/logout
```

Ela recebe um corpo parecido com:

```json
{
  "refresh_token": "valor-do-refresh-token"
}
```

Se o logout der certo, a API responde com status HTTP 200.

Se o token for inválido, se a sessão não existir ou se não for possível revogar a sessão, a API responde com status HTTP 401.

Também foram criados schemas para documentar o formato da entrada e da saída da API.

## Dependências da API

Também foi criado um arquivo de dependências.

Ele monta o `LogoutService` com:

- repositório em memória;
- serviço de auditoria por logs.

No futuro, esse ponto será usado para trocar a implementação em memória por uma implementação real com banco de dados.

## Parte 6 - Testes

Foram criados testes para garantir que o comportamento esperado está funcionando.

## Testes do LogoutService

Esses testes verificam:

- logout com sucesso;
- token vazio;
- token inválido;
- sessão não encontrada;
- sessão que não bate com o token;
- sessão expirada;
- falha ao revogar sessão;
- geração do hash do refresh token.

## Testes do repositório em memória

Esses testes verificam:

- salvar uma sessão;
- buscar sessão pelo ID;
- buscar sessão pelo hash do token;
- substituir o hash antigo quando a sessão é atualizada;
- revogar uma sessão;
- retornar erro quando tenta revogar sessão inexistente.

## Testes da auditoria

Esses testes verificam se o logout gera um log estruturado de auditoria.

## Testes da API

Esses testes verificam:

- a rota `/auth/logout` respondendo sucesso;
- a rota `/auth/logout` respondendo erro 401 quando o logout falha;
- o formato das respostas HTTP.

## Ajuste de instalação do FastAPI

Durante os testes, foi identificado que o FastAPI estava declarado no projeto, mas não estava instalado no ambiente Python usado localmente.

Também faltava o `httpx`, que é necessário para testar APIs FastAPI com `TestClient`.

Além disso, o projeto exigia Python `>=3.12.10`, mas o ambiente local estava usando Python `3.12.1`.

Por isso, os arquivos `pyproject.toml` foram ajustados para aceitar Python `>=3.12,<3.13`.

Também foi criado um extra de instalação chamado `test`, com as dependências necessárias para rodar os testes HTTP.

Depois disso, os testes de contrato HTTP passaram a rodar normalmente.

## Testes executados

Ao final, os testes relevantes passaram:

```text
47 passed
```

Isso significa que os testes executados passaram sem erro.

## Commits criados

Foram criados commits separados por etapa, para facilitar a leitura no histórico do Git.

```text
ports(LogoutSession): Desenvolvimento inicial das abstrações de logout
infra(LogoutSession): Desenvolvimento inicial da infraestrutura de logout
service(LogoutSession): Desenvolvimento inicial do caso de uso de logout
api(LogoutSession): Desenvolvimento inicial da rota de logout
tests(LogoutSession): Cobertura inicial do logout e invalidação de sessão
deps(LogoutSession): Ajusta instalação dos testes HTTP
```

O nome `LogoutSession` foi usado para não confundir este trabalho com a funcionalidade de geração de refresh token, que está sendo feita por outro desenvolvedor.

## O que ainda falta

A Parte 7 ainda não foi concluída porque depende da implementação real de refresh token.

Ainda falta integrar com:

- geração real de refresh token;
- validação real de refresh token;
- fluxo real de renovação da sessão;
- banco de dados ou persistência definitiva;
- verificação real de que um token revogado não consegue renovar a sessão.

Hoje, essa parte ainda usa mock.

Quando o outro desenvolvedor terminar a geração e validação real dos refresh tokens, será possível ligar essa implementação ao logout.

## Resumo final

Foi criada quase toda a base do logout com invalidação de sessão.

O sistema agora tem:

- contratos da aplicação;
- implementação em memória;
- auditoria;
- serviço de logout;
- rota HTTP;
- schemas da API;
- testes unitários;
- testes de contrato;
- instalação corrigida para rodar testes FastAPI.

O que falta é apenas a integração final com os refresh tokens reais, que depende de outra parte do desenvolvimento.
