# Processo de release

O processo de distribuição ainda não está configurado. Este documento separa o
que já existe do que precisa ser definido antes da primeira publicação.

## Estado atual

- Versão do app: `1.0.0` em `package.json` e `app.json`.
- Slug: `sura-app`.
- Scheme: `suraapp`.
- Pacote Android: `com.anonymous.suraapp` — provisório.
- Bundle identifier iOS: não definido.
- `eas.json`: não existe.
- Projeto EAS/owner: não definidos no repositório.
- Ambientes formais: não documentados.

Não publicar com identificadores provisórios.

## Ambientes esperados

O isolamento dos ambientes está no
[ADR-004 — Isolamento dos ambientes na nuvem](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs/ADR-004-isolamento-dos-ambientes-aws.md).

| Ambiente | Finalidade | API |
| --- | --- | --- |
| Desenvolvimento | Trabalho local e emuladores | A definir |
| Homologação | QA e aceite | A definir |
| Produção | Usuários finais | A definir |

URLs não secretas podem ser configuradas por ambiente. Credenciais e segredos não
podem usar o prefixo `EXPO_PUBLIC_`.

## Pré-requisitos para a primeira distribuição

- [ ] Definir o proprietário do projeto EAS.
- [ ] Definir pacote Android e bundle identifier iOS definitivos.
- [ ] Validar scheme e deep links.
- [ ] Criar e revisar `eas.json`.
- [ ] Definir perfis de development, preview e production.
- [ ] Definir versionamento de `version`, `android.versionCode` e
  `ios.buildNumber`.
- [ ] Configurar credenciais de assinatura nos canais aprovados.
- [ ] Configurar URLs por ambiente.
- [ ] Corrigir e validar ícones, splash e metadados das lojas.
- [ ] Publicar política de privacidade e informações de suporte.
- [ ] Executar o checklist de [testing.md](testing.md).

## Fluxo proposto

1. Garantir árvore Git limpa e revisão aprovada.
2. Instalar dependências com `npm ci`.
3. Executar lint, tipos e testes quando estiverem configurados.
4. Validar a configuração pública do Expo.
5. Atualizar versão e notas da release.
6. Gerar build de preview e executar aceite.
7. Gerar build de produção a partir do commit aprovado.
8. Submeter às lojas ou distribuir pelo canal corporativo definido.
9. Registrar versão, commit, ambiente, responsáveis e resultado.

Os comandos EAS serão adicionados somente depois que o projeto e os perfis forem
configurados. Evita-se documentar comandos que ainda não podem ser executados de
forma segura.

## Rollback e incidentes

Antes da produção, definir quando uma atualização OTA pode ser usada, critérios
para interromper rollout, responsável por rollback, compatibilidade com a API,
canal de incidentes e monitoramento pós-release.

Nunca presumir que uma atualização OTA pode corrigir alterações que exigem código
nativo ou mudanças incompatíveis de contrato.

## Registro de releases

| Versão | Build | Commit | Ambiente | Data | Responsável | Resultado |
| --- | --- | --- | --- | --- | --- | --- |
| — | — | — | — | — | — | Ainda não há release registrada |
