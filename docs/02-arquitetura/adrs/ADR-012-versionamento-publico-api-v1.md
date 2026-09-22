# ADR-012 — Versionamento público em /api/v1

| Campo | Valor |
|---|---|
| Status | Proposto |
| Data | 22/09/2026 |
| Decisores | Tech Lead e backend |

## Contexto

As rotas atuais são expostas sem versão. O SURA terá múltiplos clientes e serviços, tornando necessário evoluir contratos sem substituir todas as integrações simultaneamente.

## Decisão

O API Gateway exporá as rotas públicas sob `/api/v1`. O versionamento é aplicado uma vez no gateway, antes do domínio, por exemplo `/api/v1/auth/login`.

### Itens ainda não decididos

> **PENDENTE:** aprovar a decisão proposta acima.

> **PENDENTE:** conciliar com a seção 5.4 do [HLD geral](../hld/hld-geral-sura.md), que prevê versionamento explícito iniciando por `/v1` para as APIs REST internas entre serviços. Definir se o prefixo interno permanece independente do prefixo público.

> **PENDENTE:** definir se o versionamento também se aplica à API WebSocket exposta pelo API Gateway, prevista na seção 5.2 do HLD geral.

> **PENDENTE:** definir a política de descontinuação de versões e o prazo de migração das rotas atuais de autenticação, hoje registradas sem prefixo na seção 7 do [HLD do módulo de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/hld-do-modulo.md).

## Consequências

### Positivas

- Permite evolução controlada para futuras versões;
- cria endereço público consistente entre serviços;
- separa rotas públicas dos caminhos internos.

### Negativas e riscos

- Exige migração das URLs atuais;
- versões simultâneas aumentam custo operacional quando forem necessárias.

## Alternativas consideradas

- **Sem versão no caminho:** rejeitada pela dificuldade de mudanças incompatíveis;
- **Versão por serviço:** rejeitada por permitir versões públicas fragmentadas.

## Referências

- [Contratos OpenAPI do SURA](../../04-contratos/openapi/README.md) (contrato de API do SURA 1.0.0, seções 1 e 3);
- [HLD geral do SURA](../hld/hld-geral-sura.md), seções 5.2 e 5.4;
- [HLD do módulo de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/hld-do-modulo.md), seção 7.
