# Estratégia de testes

## Situação atual

Existem testes automatizados da camada de serviços, executados com Jest e o
preset `jest-expo`:

```bash
npm test            # execução única
npm run test:watch  # modo interativo
```

O ESLint está configurado em `eslint.config.js` (`eslint-config-expo`) e roda com
`npm run lint`. Ainda não há pipeline de CI versionado, testes de componentes,
nem verificação de tipos com escopo correto — o TypeScript inclui o diretório
local ignorado `example/`, produzindo erros que não representam o app principal.

O lint também ainda reporta erros pré-existentes de `react-hooks` em `AuthFlow`,
`LoginPanel` e `src/app/properties.jsx`, além de um import não utilizado em
`SearchFilterBar`.

Para o que não é automatizado, toda entrega deve executar o checklist manual
deste documento e registrar plataforma e resultado no pull request.

### Validação da home — 18/09/2026

- `npm test -- --runInBand`: 28 suítes e 411 testes aprovados.
- Testes de home e login repetidos após os ajustes de acessibilidade: 12 aprovados.
- ESLint dos arquivos alterados e `git diff --check`: aprovados. O lint global
  ainda encontra sete erros preexistentes no `AuthFlow`.
- `npx expo export --platform all`: bundles de web, Android e iOS gerados.
- Navegador com mocks: login, restauração, logout, bloqueio de `/home` sem sessão,
  navegação para propriedades, tarefas, lista recolhida e progresso de 0% a 100%.
  Layout conferido em larguras de 320 e 390 pixels.
- Android e iOS foram compilados; a interação em dispositivos nativos ainda
  precisa de validação manual.

## Pirâmide sugerida

### Testes unitários

Cobertos hoje em `src/services/__tests__`:

- seleção entre implementação real e mockada, e leitura segura das variáveis de
  ambiente;
- login mockado: sucesso, credenciais inválidas, usuário inativo, erro interno,
  timeout e validação de entrada;
- normalização da sessão entregue ao `AuthProvider`;
- recuperação de senha, incluindo o cenário determinístico de erro;
- redefinição de senha com token válido, inválido e expirado;
- paginação, pesquisa e filtros de propriedades;
- cadastro e edição de propriedade: validação de campo, autorização por papel,
  CNPJ duplicado e os cenários determinísticos de erro;
- regra do arrasto dos colaboradores vinculados (limite, arrasto rápido e
  desistência) e a linha do colaborador, com Gesture Handler e Reanimated
  mockados;
- inativação de propriedade e desvínculo de usuários (mover e inativar),
  incluindo a recusa enquanto houver usuários vinculados;
- permissões do usuário;
- garantia de que `fetch` não é chamado no modo mock, e de que a chamada real
  acontece quando os mocks estão desligados.

`src/services/__tests__/device-unlock-and-renewal.test.js` cobre os critérios da
TASK-AUTH-019 contra a API real simulada (espião em `fetch`), com
`expo-secure-store`, `expo-crypto`, `expo-file-system`,
`expo-local-authentication` e `expo-network` substituídos por versões em
memória: identificador de dispositivo, reinstalação, desbloqueio antes da
renovação, recusa e ausência de desbloqueio, identificador fora de logs,
renovação única, estados da retomada e HTTP 401 nas chamadas autenticadas.

Ainda falta: limpeza após falha de persistência.

### Testes de componentes

O painel tem testes em `src/features/home/__tests__`: ciclo de três estados,
contadores, progresso de 0% a 100%, lista vazia e tarefa oculta por “Ver menos”.
Os testes de `src/features/auth/__tests__/home-navigation.test.js` verificam que
o login só navega após autenticar e salvar a sessão, falhas mantêm o formulário
aberto, o logout aguarda a limpeza do armazenamento e a abertura com sessão
guardada passa pela retomada (sucesso, login, sem conexão e conexão perdida).
Os de `src/features/auth/__tests__/password-policy.test.js` cobrem a política de
senha da TASK-AUTH-020: medição em bytes UTF-8 com caracteres de um e de vários
bytes, limite de 72 bytes no login sem truncagem, regras de composição da nova
senha e o indicador `PasswordRequirements`.

Cobrir validação dos formulários, visibilidade da senha, navegação do `AuthFlow`,
mensagens, estados de loading e filtros de menu por permissão.

### Testes de integração

Os cenários de login bem-sucedido, credenciais inválidas, conta inativa e timeout
já são exercitados pela camada de mocks, assim como a renovação recusada e sem
resposta. Faltam expiração e logout.

### Testes ponta a ponta

Adicionar depois que as rotas e contratos estabilizarem. O conjunto mínimo deve
cobrir login, restauração da sessão, logout e redefinição de senha.

## Checklist manual

Executar em Android, iOS e web quando a mudança afetar código compartilhado.

### Inicialização

- [ ] O app inicia sem tela branca ou erro no console.
- [ ] Splash e fontes terminam de carregar.
- [ ] Durante a animação de abertura, nada do app aparece por cima ou ao redor.
- [ ] Depois da abertura, a landing aparece com o login fechado, com ou sem
      sessão salva (com sessão, a biometria é pedida sobre a landing).
- [ ] A landing page se adapta a diferentes tamanhos de tela.
- [ ] Com `EXPO_PUBLIC_USE_MOCKS=false`, a ausência da variável de API produz
      erro compreensível.
- [ ] Com `EXPO_PUBLIC_USE_MOCKS=true`, o app inicia e navega sem backend.

### Login

- [ ] Teclado não encobre o campo focado.
- [ ] Mostrar/ocultar senha funciona.
- [ ] Uma senha com mais de 72 bytes em UTF-8 (por exemplo, 37 letras “é”)
      mostra “Sua senha é muito longa.” e não é enviada; com 36 “é”, é enviada.
- [ ] Login válido navega para `/home`.
- [ ] Credenciais inválidas exibem mensagem apropriada.
- [ ] Conta bloqueada/inativa exibe mensagem apropriada.
- [ ] Timeout ou API indisponível não trava a interface.
- [ ] Múltiplos toques não geram requisições duplicadas, quando houver loading.

### Sessão

- [ ] Reabrir o app com sessão salva pede biometria ou PIN depois da animação de
      abertura e, desbloqueado, abre a home sem tela de sucesso.
- [ ] Cancelar ou recusar o desbloqueio abre o login com “Entre com seu e-mail e
      sua senha para continuar.”
- [ ] Aparelho só com PIN aceita o PIN; aparelho sem biometria nem PIN abre o
      login direto.
- [ ] Em modo avião, depois do desbloqueio aparece “Sem conexão”; **Tentar
      novamente** pede o desbloqueio de novo.
- [ ] `retomada-recusada@sura.test` (mock) termina no login;
      `retomada-sem-resposta@sura.test` mostra a mensagem de conexão perdida e
      **Ir para o login**.
- [ ] No iOS, desinstalar e reinstalar exige login por e-mail e senha.
- [ ] O Face ID mostra o texto de permissão do `app.json`.
- [ ] Logout remove os dados e retorna à landing page.
- [ ] As rotas `/home`, `/properties` e `/sectors` redirecionam sem autenticação.

### Home

- [ ] Após o login, a home inicia com 4 pendentes, 0 em andamento, 0 concluídas e 0%.
- [ ] Primeiro toque deixa a tarefa em andamento; segundo conclui e soma 25%;
      terceiro retorna a pendente e remove os 25%.
- [ ] “Ver todas” revela a quarta tarefa; recolher a lista preserva os indicadores.
- [ ] Concluir todas resulta em 0 pendentes, 0 em andamento, 4 concluídas e 100%.
- [ ] Os cartões de indicadores rolam horizontalmente em telas estreitas.
- [ ] A página rola até a atividade recente e respeita a área segura inferior.
- [ ] Busca e notificações ficam estáticas; lembretes e atividade não mudam ao tocar nas tarefas.
- [ ] O menu abre propriedades e setores e permite sair da conta.
- [ ] Leitor de tela anuncia a tarefa, seu estado e a porcentagem do progresso.

### Recuperação e ajuda

- [ ] E-mail vazio é rejeitado.
- [ ] Solicitação válida mostra confirmação sem enumerar contas.
- [ ] Reenvio respeita limites definidos pelo backend.
- [ ] FAQ abre, fecha e navega para o fluxo correto.
- [ ] Voltar mantém um histórico coerente.

### Propriedades

- [ ] Sem `structures.properties.update`, o lápis da listagem e as ações dos
      detalhes não aparecem.
- [ ] A edição abre com todos os campos preenchidos, inclusive responsável e
      foto atual.
- [ ] O seletor de status não oferece "Inativa", exceto quando a propriedade já
      está inativa.
- [ ] Passar de inativa para ativa ou em implantação pede confirmação, e
      cancelar não salva nada.
- [ ] Salvar mostra a confirmação e os detalhes já refletem a alteração.
- [ ] Sair com alterações pendentes pede confirmação de descarte.
- [ ] "Inativar" não aparece para uma propriedade já inativa.
- [ ] Sem colaboradores vinculados, "Inativar propriedade" só habilita com o nome
      completo: aceita qualquer combinação de maiúsculas e minúsculas e ignora
      espaços sobrando (nas pontas ou repetidos entre as palavras), mas exige
      as mesmas letras, acentos e o espaço entre as palavras; cancelar não
      inativa nada.
- [ ] Após inativar, o selo e o histórico dos detalhes já mostram "Inativa".
- [ ] Com colaboradores vinculados, o aviso aparece e "Continuar" abre a tela de
      colaboradores vinculados, com o lembrete de que ninguém pode ficar
      vinculado.
- [ ] O botão "Colaboradores vinculados" do resumo organizacional abre a mesma tela,
      sem o lembrete da inativação, e só aparece para quem pode editar.
- [ ] Na tela de colaboradores vinculados, "Selecionar todos" respeita a busca e
      "Limpar seleção" desmarca inclusive o que a busca esconde.
- [ ] Como RH ou admin, a lista mostra CPF e e-mail, e a busca encontra por
      CPF com ou sem pontuação. Para os demais perfis, CPF e e-mail não
      aparecem nem vêm na resposta do serviço.
- [ ] Arrastar um colaborador para a esquerda revela, desde o primeiro
      movimento, o fundo vermelho com o ícone de inativar; para a direita, o
      fundo da marca com o ícone de mover.
- [ ] Ao abrir a tela, o primeiro colaborador faz uma vez um vai e volta curto
      mostrando as duas cores, sem abrir modal. Não repete ao buscar, rolar ou
      voltar à lista, e não acontece com redução de movimento ligada.
- [ ] Soltar antes do limite devolve o card; soltar depois abre o modal da
      ação só para aquele colaborador, com o card fora do lugar. Cancelar o
      modal traz o card de volta, e a seleção não muda.
- [ ] Rolar a lista na vertical não arrasta cards sem querer.
- [ ] Com leitor de tela, as ações "Inativar" e "Mover para outra propriedade"
      aparecem no card.
- [ ] A lista começa com 10 usuários, cada "Ver mais" acrescenta 10, o botão
      some quando não há mais ninguém e uma busca nova volta aos 10 primeiros.
- [ ] Mover e inativar usuários atualizam a contagem. Quando a ação leva o
      último usuário, aparece a pergunta de voltar para a propriedade — exceto
      se a tela veio da inativação: aí abre direto a confirmação da inativação,
      e ao concluir o aviso "Propriedade inativada" volta para os detalhes, já
      como "Inativa". Cancelar a confirmação mantém na tela.
- [ ] Abrir a tela de uma propriedade que já não tem usuários mostra só
      "Nenhum colaborador vinculado", sem a pergunta de voltar.

### Arquivos

Cenários do mock em [mocks.md](mocks.md#arquivos). Os testes de
`src/features/files/__tests__/file-screens.test.js` cobrem os estados das três
telas sobre o mock; o checklist confere o que eles não alcançam.

- [ ] "Arquivos" aparece no menu para admin, RH e gestor, e não para as demais
      contas.
- [ ] A galeria abre em Android e iOS, e uma foto HEIC do iPhone é aceita.
- [ ] Busca, filtros, chips e "Limpar filtros" restringem e devolvem a lista.
- [ ] Um envio aparece como "Em verificação" e, cerca de 5 s depois, como
      "Liberado", já na lista ao voltar.
- [ ] Um arquivo com `recusad` no nome termina como "Arquivo recusado".
- [ ] A pré-visualização de "Teste – acesso que expira em 30 s" some aos 30 s,
      e "Solicitar novo acesso" a traz de volta.
- [ ] Sair do envio com arquivo escolhido pede "Descartar este envio?".
- [ ] O voltar do Android volta uma etapa do envio e, na primeira, sai dele.

### Teclado

- [ ] Em toda tela ou modal com campo, focar um campo (texto e numérico) o
      centraliza na faixa acima do teclado — inclusive o nome no modal de
      inativação e a busca da tela de colaboradores vinculados.
- [ ] Trocar de um campo alfabético para um numérico, com o teclado aberto,
      mantém o campo novo centralizado.
- [ ] Nenhum aviso "Campo focado fora de um KeyboardAwareScrollView" aparece no
      console.

### Acessibilidade

- [ ] Botões possuem rótulos compreensíveis por leitor de tela.
- [ ] Ordem de foco acompanha a ordem visual.
- [ ] Texto continua legível com fonte ampliada.
- [ ] Contraste é suficiente em temas claro e escuro.
- [ ] A interface não depende apenas de cor para comunicar estado.

## Critérios mínimos para CI

Quando configurada, a CI deve executar em instalação limpa:

1. instalação determinística com `npm ci`;
2. `npm run lint` sem perguntas ou alterações automáticas;
3. verificação de tipos com escopo correto;
4. `npm test` — testes unitários e, quando existirem, de componentes;
5. validação da configuração do Expo;
6. build ou exportação de fumaça para as plataformas suportadas.

Os itens 1, 2 e 4 já são executáveis. O item 3 depende de corrigir o escopo do
`tsconfig.json`, e os itens 5 e 6 ainda precisam ser definidos.
