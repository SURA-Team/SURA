# ADR-006 — Proteção e armazenamento de senhas

- Status: Proposto
- Data: 2026-09-21
- Decisores: Tech Lead, Segurança e responsável pelo módulo de Autenticação

## Contexto

O documento legado exige hash seguro e cita `bcrypt`, sem registrar parâmetros, estratégia de evolução, uso de pepper, tratamento de senhas antigas ou política de custo. A escolha precisa resistir a ataques offline e permitir atualização segura conforme a capacidade da infraestrutura evoluir.

Política de composição, tamanho e bloqueio de senha é uma decisão de Segurança e Produto relacionada, mas não deve ser confundida com a escolha técnica de armazenamento.

## Decisão

> **PENDENTE:** selecionar e aprovar:
>
> - função de derivação de senha e parâmetros mínimos;
> - forma de calibração do custo no ambiente produtivo;
> - formato versionado de armazenamento;
> - estratégia de rehash após autenticação bem-sucedida;
> - necessidade, custódia e rotação de pepper;
> - tratamento de credenciais existentes e de falhas de migração;
> - limites operacionais para evitar negação de serviço pelo custo do hash.

Até a aprovação, a menção a `bcrypt` permanece como proposta da fonte legada, não como padrão vigente.

## Consequências

- O contrato funcional de login não muda, mas implementação, capacidade e tempo de resposta dependem dos parâmetros;
- Um formato versionado permite elevar o custo ou trocar o algoritmo gradualmente;
- Rehash oportunista reduz a necessidade de migração em massa, mas mantém hashes antigos até novo login ou redefinição;
- Pepper adiciona uma barreira quando somente o banco é comprometido e exige gestão segura de segredo;
- Parâmetros excessivos podem facilitar negação de serviço; parâmetros fracos reduzem a resistência a ataques offline.

## Alternativas consideradas

- **Argon2id:** função com custo de memória configurável e proteção contra diferentes classes de ataque, exigindo suporte confiável na plataforma;
- **bcrypt:** amplamente suportado e citado no legado, com limitações próprias e necessidade de definir fator de custo e tratamento de entrada;
- **PBKDF2:** opção disponível em bibliotecas padronizadas, dependente de iterações e função pseudoaleatória adequadas;
- **Hash rápido sem derivação específica para senha:** descartado por não oferecer custo apropriado contra tentativas offline;
- **Criptografia reversível:** descartada porque a aplicação não precisa recuperar a senha original.

## Critérios para decisão

- recomendação da área de Segurança;
- suporte maduro no runtime Python utilizado;
- latência aceitável de autenticação sob a carga esperada;
- disponibilidade de gestão de segredos caso seja adotado pepper;
- estratégia para importação ou evolução de credenciais existentes.

## Referências

- [Regras de negócio de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/regras-de-negocio.md)
- [Requisitos não funcionais do módulo](../requisitos-nao-funcionais/autenticacao-e-acessos.md)
