# Estratégia de testes

## Situação atual

Não há testes automatizados ou pipeline de CI versionados. O comando de lint não
é reproduzível sem configurar ESLint, e o TypeScript inclui o diretório local
ignorado `example/`, produzindo erros que não representam o app principal.

Até a automação ser criada, toda entrega deve executar o checklist manual deste
documento e registrar plataforma e resultado no pull request.

## Pirâmide sugerida

### Testes unitários

Priorizar validação da URL da API, normalização da resposta de login, conversão de
erros, expiração e restauração da sessão e limpeza após falha de persistência.

### Testes de componentes

Cobrir validação dos formulários, visibilidade da senha, navegação do `AuthFlow`,
mensagens, estados de loading e filtros de menu por permissão.

### Testes de integração

Usar uma API simulada para verificar login bem-sucedido, credenciais inválidas,
conta inativa, timeout, recuperação, expiração, refresh e logout.

### Testes ponta a ponta

Adicionar depois que as rotas e contratos estabilizarem. O conjunto mínimo deve
cobrir login, restauração da sessão, logout e redefinição de senha.

## Checklist manual

Executar em Android, iOS e web quando a mudança afetar código compartilhado.

### Inicialização

- [ ] O app inicia sem tela branca ou erro no console.
- [ ] Splash e fontes terminam de carregar.
- [ ] A landing page se adapta a diferentes tamanhos de tela.
- [ ] A ausência da variável de API produz erro compreensível.

### Login

- [ ] Teclado não encobre o campo focado.
- [ ] Mostrar/ocultar senha funciona.
- [ ] Login válido navega para `/home`.
- [ ] Credenciais inválidas exibem mensagem apropriada.
- [ ] Conta bloqueada/inativa exibe mensagem apropriada.
- [ ] Timeout ou API indisponível não trava a interface.
- [ ] Múltiplos toques não geram requisições duplicadas, quando houver loading.

### Sessão

- [ ] Reabrir o app restaura uma sessão válida.
- [ ] Uma sessão expirada é removida.
- [ ] Logout remove os dados e retorna à landing page.
- [ ] A rota `/home` não é acessível sem autenticação, quando o guard existir.

### Recuperação e ajuda

- [ ] E-mail vazio é rejeitado.
- [ ] Solicitação válida mostra confirmação sem enumerar contas.
- [ ] Reenvio respeita limites definidos pelo backend.
- [ ] FAQ abre, fecha e navega para o fluxo correto.
- [ ] Voltar mantém um histórico coerente.

### Acessibilidade

- [ ] Botões possuem rótulos compreensíveis por leitor de tela.
- [ ] Ordem de foco acompanha a ordem visual.
- [ ] Texto continua legível com fonte ampliada.
- [ ] Contraste é suficiente em temas claro e escuro.
- [ ] A interface não depende apenas de cor para comunicar estado.

## Critérios mínimos para CI

Quando configurada, a CI deve executar em instalação limpa:

1. instalação determinística com `npm ci`;
2. lint sem perguntas ou alterações automáticas;
3. verificação de tipos com escopo correto;
4. testes unitários e de componentes;
5. validação da configuração do Expo;
6. build ou exportação de fumaça para as plataformas suportadas.

As ferramentas e scripts definitivos ainda precisam ser escolhidos e adicionados
ao `package.json` antes que esses comandos sejam tratados como obrigatórios.
