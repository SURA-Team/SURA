# Modelo de dados: Validação de CNPJ, CEP e telefone

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-11-24

Esta funcionalidade não cria entidade, tabela nem coluna, e não tem migração (pesquisa, D8). Ela muda o que os campos abaixo aceitam na entrada e a forma em que são gravados. As regras de cada campo estão em [contracts/regras-de-formato.md](contracts/regras-de-formato.md).

## Propriedade (Serviço de Estrutura Organizacional)

| Campo no contrato | Coluna | Entrada aceita | Forma gravada | Obrigatório | Operações |
| --- | --- | --- | --- | --- | --- |
| `document` | `properties.document`, `String(14)`, único | CNPJ só com números ou com letras, com ou sem máscara, letras maiúsculas ou minúsculas | 14 caracteres, letras em maiúsculas, sem máscara | Sim | `createProperty`, `updateProperty` |
| `zipCode` | `properties.zip_code`, `String(16)` | CEP com 8 dígitos, com ou sem máscara | 8 dígitos | Sim | `createProperty`, `updateProperty` |
| `phone` | `properties.phone`, `String(32)`, nulo | Telefone fixo ou celular do Brasil, com ou sem máscara e com ou sem `+55` | 10 ou 11 dígitos, sem o código do país | Não; vazio ou ausente não é validado | `createProperty`, `updateProperty` |

- A unicidade do CNPJ (`PROPERTY_ALREADY_EXISTS`) continua como está e passa a comparar a forma gravada. Por isso, `12abc34501de35` e `12ABC34501DE35` são o mesmo CNPJ.
- `updateProperty` substitui a propriedade inteira: CNPJ e CEP são sempre enviados e validados (pesquisa, D8).
- A consulta de empresa (`lookupCompanyByDocument`) não grava nada: ela valida o `document` pela mesma regra e devolve o CNPJ na forma gravada.

## Usuário (Serviço de Usuários)

| Campo no contrato | Coluna | Entrada aceita | Forma gravada | Obrigatório | Operações |
| --- | --- | --- | --- | --- | --- |
| `phone` | `users.phone`, `Text` | Telefone fixo ou celular do Brasil, com ou sem máscara e com ou sem `+55` | 10 ou 11 dígitos, sem o código do país | Sim no autocadastro; opcional no perfil | `completeMyRegistration`, `updateMyProfile` |
| `address.postalCode` | `users.address_postal_code`, `String(8)` | CEP com 8 dígitos, com ou sem máscara | 8 dígitos | Sim quando `address` é enviado | `completeMyRegistration`, `updateMyProfile` |

- `updateMyProfile` valida só os campos enviados (`PATCH`).
- A auditoria do perfil registra o telefone anterior e o novo como hoje, já normalizados. O CEP continua fora da auditoria em texto claro, como o endereço.

## Registros anteriores à regra

Ficam como estão (FR-010). As respostas os devolvem como foram gravados, e os schemas de resposta não ganham `pattern`, para que um registro antigo não quebre o teste de contrato.

## Motivo da recusa

| Valor de `details.reason` | Quando |
| --- | --- |
| `invalid_format` | Caractere fora do permitido, quantidade errada, celular sem o 9 depois do DDD ou código de país diferente de `+55` |
| `invalid_check_digit` | Dígito verificador do CNPJ que não confere, ou CNPJ com todos os caracteres iguais |
| `invalid_area_code` | DDD fora da lista da Anatel |
