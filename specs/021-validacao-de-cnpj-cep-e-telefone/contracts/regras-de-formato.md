# Regras de formato de CNPJ, CEP e telefone

**Spec**: [spec.md](../spec.md) | **Plano**: [plan.md](../plan.md) | **Data**: 2026-11-24

Este é o contrato de comportamento da validação que o `sura-common` (servidor) e o aplicativo implementam do mesmo jeito. O contrato HTTP oficial continua nos arquivos de `docs/04-contratos/openapi/`: o [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml) e o [Contrato OpenAPI de Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml). Esta pasta não os substitui (princípio II da constituição). As decisões técnicas e os motivos estão na [pesquisa](../research.md).

## Normalização (D2)

Aplicada a todo valor recebido, antes da validação:

1. Retirar os espaços das pontas.
2. Só no telefone: se o texto começa com `+`, ele precisa começar com `+55`, que é retirado; outro código de país é recusado com `invalid_format`.
3. Retirar os caracteres de máscara: espaço, `.`, `/`, `-`, `(` e `)`.
4. Só no CNPJ: passar as letras a maiúsculas.

O que sobra é validado e, se válido, é a forma gravada.

## Validação

| Campo | Válido quando | Motivo da recusa |
| --- | --- | --- |
| CNPJ | 14 caracteres; as 12 primeiras posições com `0-9` ou `A-Z`, as 2 últimas com `0-9` | `invalid_format` |
| CNPJ | Os 2 dígitos verificadores conferem pelo módulo 11 (valor do caractere = código ASCII − 48) e os 14 caracteres não são todos iguais | `invalid_check_digit` |
| CEP | 8 dígitos | `invalid_format` |
| Telefone | 10 dígitos, ou 11 dígitos com o terceiro igual a `9` | `invalid_format` |
| Telefone | Os 2 primeiros dígitos são um DDD da lista abaixo | `invalid_area_code` |

As verificações seguem a ordem da tabela, e a primeira que falha dá o motivo.

### DDDs aceitos

Lista oficial da Anatel, com 67 códigos (resposta da pergunta 3 do `/speckit-clarify`, na spec):

`11 12 13 14 15 16 17 18 19 21 22 24 27 28 31 32 33 34 35 37 38 41 42 43 44 45 46 47 48 49 51 53 54 55 61 62 63 64 65 66 67 68 69 71 73 74 75 77 79 81 82 83 84 85 86 87 88 89 91 92 93 94 95 96 97 98 99`

## Resposta do servidor

Valor recusado: HTTP 400, no envelope padrão.

```json
{
  "success": false,
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Um ou mais campos são inválidos.",
    "details": { "field": "document", "reason": "invalid_check_digit" }
  }
}
```

`details.field` é o nome do campo no corpo ou no parâmetro: `document`, `zipCode`, `phone` ou `address.postalCode`. O valor recebido nunca aparece na resposta nem no log (ADR-011 e FR-007).

## Casos de teste

Os testes do `sura-common` e os do aplicativo implementam todas as linhas abaixo (pesquisa, D10).

### CNPJ

| Entrada | Resultado | Forma gravada ou motivo |
| --- | --- | --- |
| `46905193000120` | Aceito | `46905193000120` |
| `46.905.193/0001-20` | Aceito | `46905193000120` |
| ` 46 905 193 0001 20 ` | Aceito | `46905193000120` |
| `12ABC34501DE35` | Aceito | `12ABC34501DE35` |
| `12.abc.345/01de-35` | Aceito | `12ABC34501DE35` |
| `46905193000121` | Recusado | `invalid_check_digit` |
| `12ABC34501DE36` | Recusado | `invalid_check_digit` |
| `00000000000000` | Recusado | `invalid_check_digit` |
| `4690519300012` | Recusado | `invalid_format` |
| `469051930001200` | Recusado | `invalid_format` |
| `12ABC34501DEA5` | Recusado | `invalid_format` |
| `4690519300012#` | Recusado | `invalid_format` |
| `12ÁBC34501DE35` | Recusado | `invalid_format` |

### CEP

| Entrada | Resultado | Forma gravada ou motivo |
| --- | --- | --- |
| `80010000` | Aceito | `80010000` |
| `80010-000` | Aceito | `80010000` |
| `80.010-000` | Aceito | `80010000` |
| `00000000` | Aceito | `00000000` |
| `8001000` | Recusado | `invalid_format` |
| `800100000` | Recusado | `invalid_format` |
| `8001A000` | Recusado | `invalid_format` |

### Telefone

| Entrada | Resultado | Forma gravada ou motivo |
| --- | --- | --- |
| `41999998888` | Aceito | `41999998888` |
| `(41) 99999-8888` | Aceito | `41999998888` |
| `+55 41 99999-8888` | Aceito | `41999998888` |
| `+5541999998888` | Aceito | `41999998888` |
| `4133334444` | Aceito | `4133334444` |
| `(41) 3333-4444` | Aceito | `4133334444` |
| `55999998888` | Aceito (DDD 55, Rio Grande do Sul) | `55999998888` |
| `5541999998888` | Recusado: o `55` sem `+` não é código de país | `invalid_format` |
| `41899998888` | Recusado: celular sem o 9 | `invalid_format` |
| `419999988` | Recusado | `invalid_format` |
| `41 9999A-8888` | Recusado | `invalid_format` |
| `+1 415 555 0100` | Recusado | `invalid_format` |
| `+55` | Recusado | `invalid_format` |
| `20999998888` | Recusado | `invalid_area_code` |
| `0133334444` | Recusado | `invalid_area_code` |

O telefone da propriedade vazio ou ausente não é validado (spec, história 2, cenário 4).
