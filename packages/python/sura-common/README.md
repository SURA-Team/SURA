# sura-common

Pacote Python comum aos serviços do SURA. Guarda só código transversal pequeno, sem regra de negócio de um serviço, sem acesso a banco e sem dependência de outro serviço (veja "Organização do monorepo" no [`AGENTS.md`](../../../AGENTS.md)).

## Módulos

| Módulo | O que oferece |
| --- | --- |
| `sura_common.errors` | `SuraError`, o erro base com código, mensagem e detalhes |
| `sura_common.formats` | Normalização e validação de CNPJ, CEP e telefone do Brasil |
| `sura_common.logging` | Registro de log estruturado e o filtro que omite os valores da query string no log de acesso do uvicorn |
| `sura_common.responses` | Envelopes de resposta de sucesso e de erro |
| `sura_common.service_auth` | Token de serviço do ADR-031: a verificação no destino (`ServiceTokenVerifier`) e o pedido, o cache e a renovação no chamador (`ServiceTokenProvider`) |
| `sura_common.tracing` | Propagação do identificador de correlação |

## `sura_common.formats`

Funções puras, sem Pydantic, banco ou rede, usadas pelo `org-api` e pelo `users-api` nos campos de CNPJ, CEP e telefone. As regras, a lista de DDDs e a tabela de casos estão em [`specs/021-validacao-de-cnpj-cep-e-telefone/contracts/regras-de-formato.md`](../../../specs/021-validacao-de-cnpj-cep-e-telefone/contracts/regras-de-formato.md) (SPEC-021, decisão DOC-062).

| Função | Devolve |
| --- | --- |
| `normalize_cnpj(valor)` | O CNPJ com 14 caracteres, sem máscara e com as letras em maiúsculas |
| `normalize_postal_code(valor)` | O CEP com 8 dígitos |
| `normalize_phone(valor)` | O telefone com 10 ou 11 dígitos, sem o código do país |

Cada função aceita o valor com máscara e devolve a forma que o serviço grava. Quando o valor é recusado, ela levanta `FormatValidationError`, cujo atributo `reason` é `invalid_format`, `invalid_check_digit` ou `invalid_area_code` (constantes `REASON_*`, reunidas em `REASONS`). O erro nunca guarda o valor recebido, para que ele não chegue à resposta nem ao log.

Nos serviços, o schema HTTP transforma a recusa num erro de validação do Pydantic cujo tipo é o motivo, e a resposta `VALIDATION_ERROR` leva esse motivo em `details.reason`:

```python
from pydantic_core import PydanticCustomError
from sura_common.formats import FormatValidationError, normalize_phone


def validar_telefone(valor: str) -> str:
    try:
        return normalize_phone(valor)
    except FormatValidationError as exc:
        raise PydanticCustomError(exc.reason, "Telefone invalido.") from None
```

Os tipos prontos ficam em `services/org-api/src/org_api/api/schemas/formats.py` e em `services/users-api/src/users_api/api/formats.py`. O aplicativo repete as mesmas regras em `apps/mobile/src/services/validation/brazilian-formats.js`, e os testes dos dois lados implementam a mesma tabela de casos.

## `sura_common.service_auth`

O serviço de destino confere o token com `ServiceTokenVerifier`, que lê o JWK Set da Auth API por uma função recebida do serviço. O serviço chamador obtém o token com `ServiceTokenProvider`, que monta o pedido de `issueServiceToken` (`POST /auth/service-tokens`), guarda um token por destino até 60 segundos antes de vencer (ou até a metade da validade, se ela for menor) e descarta o token que o destino recusar, por `invalidate`. A chamada HTTP fica com o serviço, numa função que recebe o corpo e a correlação e devolve o JSON da resposta 200; qualquer outra resposta, ou a falha de rede, vira `ServiceTokenUnavailableError`, com o status ou o tipo da falha. O segredo não entra em log, em erro nem no `repr`.

## Testes

Na raiz do repositório:

```bash
python -m ruff check packages/python/sura-common
python -m pytest packages/python/sura-common
```
