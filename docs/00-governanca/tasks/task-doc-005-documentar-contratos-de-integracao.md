# TASK-DOC-005 — Documentar os contratos de integração

## Objetivo

Registrar contratos versionados e rastreáveis para as integrações REST, WebSocket e eventuais eventos confirmados do SURA.

## Contexto

O HLD geral determina OpenAPI para interfaces REST e um contrato separado para o WebSocket do Chat. O repositório ainda não contém esses contratos. Endpoints, payloads e eventos só podem ser documentados a partir de comportamento funcional e decisões técnicas confirmados.

## Dependências

- documentação do módulo priorizado preparada conforme [TASK-DOC-004](task-doc-004-preparar-documentacao-tecnica-dos-modulos.md);
- requisitos, regras e Feature Specs fornecidos por Produto;
- fluxos e especificações de UX/UI aplicáveis;
- HLDs e ADRs vigentes;
- validações das equipes consumidoras e provedoras de cada contrato.

## Escopo

- inventariar integrações públicas e internas necessárias às features priorizadas;
- criar ou atualizar contratos OpenAPI em `docs/04-contratos/openapi/`;
- criar ou atualizar o contrato WebSocket em `docs/04-contratos/websocket/` quando o Chat for priorizado;
- documentar eventos em `docs/04-contratos/eventos/` somente quando sua adoção estiver confirmada;
- registrar autenticação, autorização, entradas, saídas, erros, versionamento e exemplos coerentes com os schemas;
- vincular operações a módulos, requisitos, regras, features e ADRs aplicáveis.

## Fora do escopo

- inventar endpoints, campos, códigos de erro ou eventos;
- adotar mensageria ou outro mecanismo de integração sem decisão arquitetural;
- repetir contratos completos em documentos Markdown quando a fonte adequada for OpenAPI;
- detalhar layout ou comportamento visual da interface.

## Critérios de aceite

- [ ] Cada contrato implementável está representado no formato previsto para seu tipo de integração.
- [ ] Operações informam autenticação, autorização, entradas, respostas de sucesso e erros confirmados.
- [ ] Exemplos são válidos em relação aos schemas correspondentes.
- [ ] Versionamento e compatibilidade estão explícitos quando definidos pelas fontes.
- [ ] Requisitos, regras, features e decisões relacionadas estão referenciados sem duplicação integral.
- [ ] Lacunas que impedem a implementação estão marcadas como `PENDENTE`.
- [ ] Os contratos foram revisados por equipes consumidoras e provedoras.

## Pendências

> **PENDENTE:** confirmar a ordem dos contratos conforme as features priorizadas.

> **PENDENTE:** definir a ferramenta e o processo de validação automática dos contratos.
