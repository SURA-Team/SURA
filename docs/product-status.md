# Estado do produto

Atualizado em 4 de setembro de 2026.

Este inventário diferencia interface pronta de integração funcional. Atualize-o
sempre que um fluxo mudar de estado.

## Legenda

- **Implementado:** fluxo principal integrado no código atual.
- **Parcial:** há integração, mas faltam partes essenciais.
- **Simulado:** a interface responde localmente, sem operação real correspondente.
- **Planejado:** estrutura ou intenção presente, sem fluxo utilizável.

## Funcionalidades

| Área | Estado | Observação |
| --- | --- | --- |
| Landing page | Implementado | Abre o painel de autenticação |
| Login | Implementado | Chama `/auth/login`, persiste a sessão e navega para `/home` |
| Restauração da sessão | Parcial | Restaura dados, mas não governa a navegação |
| Logout | Parcial | Limpa a sessão local; não há revogação remota |
| Recuperação de senha | Parcial | Solicita o link, mas o app não conclui o reset |
| Ajuda/FAQ | Implementado | Conteúdo local e estático |
| Contato com suporte | Simulado | Mostra confirmação sem enviar os dados |
| Seleção de assunto | Simulado | Campo visual sem seletor |
| Anexo de imagem | Simulado | Botão visual sem seleção ou upload |
| Home autenticada | Planejado | Exibe somente uma mensagem provisória |
| Menu e permissões | Parcial | Estrutura pronta, apenas a home está disponível |
| Proteção de rotas | Planejado | Não existe guard central |
| Refresh de token | Planejado | Refresh token é armazenado, mas não utilizado |
| Deep link de reset | Planejado | O scheme existe, sem rota de conclusão |

## Próximos marcos sugeridos

### M1 — Base de engenharia reproduzível

- configurar ESLint sem instalação interativa;
- corrigir o escopo do TypeScript;
- remover ou corrigir o script `reset-project`;
- fixar a versão suportada de Node;
- adicionar CI com validações mínimas.

### M2 — Autenticação completa

- proteger as rotas;
- tratar restauração antes de renderizar a navegação;
- definir refresh e revogação;
- concluir reset de senha via deep link;
- alinhar recuperação por e-mail versus telefone.

### M3 — Suporte funcional

- escolher e integrar o serviço de atendimento;
- validar os campos;
- implementar assunto e anexos;
- definir tratamento e retenção dos dados;
- confirmar SLA exibido ao usuário.

### M4 — Primeira distribuição

- substituir identificadores provisórios;
- configurar ambientes e EAS;
- validar ícones e splash;
- concluir testes de dispositivo e acessibilidade;
- aprovar termos e política de privacidade.

## Responsáveis e datas

Responsáveis, prioridades de negócio e datas-alvo não podem ser inferidos do
repositório e devem ser preenchidos pelo time de produto.
