# S.U.R.A. – Sistema Unificado Rede Andrade

## Visão Geral

O **S.U.R.A. (Sistema Unificado Rede Andrade)** é uma plataforma corporativa **multiplataforma (Desktop e Mobile)** criada para centralizar **pessoas, processos, documentos e comunicação** da Rede Andrade em um único ambiente **padronizado, seguro e escalável**.

O sistema atua como o **hub central da operação hoteleira**, apoiando **governança, eficiência operacional, compliance e crescimento sustentável**.

---

## Objetivo

Unificar e organizar a operação corporativa da Rede Andrade, eliminando a fragmentação de informações e processos, garantindo:

- Padronização operacional  
- Rastreabilidade e controle de dados  
- Comunicação interna clara e auditável  
- Segurança da informação e compliance  

---

## Público-Alvo

A plataforma atende diferentes perfis, com níveis distintos de acesso:

- Funcionários operacionais  
- Gestores de setor  
- Gerentes de hotel e regionais  
- Equipes corporativas e administrativas  
- Diretoria, auditoria, compliance e TI  

---

## Principais Problemas Resolvidos

- Fragmentação da informação em múltiplos sistemas e canais  
- Comunicação interna ineficiente e não rastreável  
- Falta de padronização de processos entre hotéis e setores  
- Riscos operacionais e legais por ausência de controle e auditoria  
- Baixa visibilidade de performance e engajamento  

---

## Funcionalidades-Chave

- Base corporativa única de usuários, hotéis e hierarquias  
- Comunicação interna estruturada (chat e chamados)  
- Agenda e organização operacional  
- Repositório seguro de documentos e controle de prazos  
- Procedimentos padrão, treinamentos e materiais de apoio  
- Indicadores de desempenho, pontuação e ranking  

---

## Diferencial Estratégico

O **S.U.R.A.** integra **pessoas, processos, comunicação, documentos e conhecimento** em uma única plataforma, oferecendo uma **visão sistêmica da operação hoteleira** e sustentando a evolução da Rede Andrade.

---

## Status

### V1.0 - Módulo de Cadastros

📌 **Em desenvolvimento**

---

## Convencao de Comandos

Os comandos de desenvolvimento devem ser expostos a partir da raiz do monorepo
sempre que possivel. Durante a migracao, o frontend continua em `frontend/`,
mas ja pode ser acionado pelo workspace npm raiz.

### Frontend

```bash
npm run web:dev
npm run web:test
npm run web:build
npm run web:lint
```

### Backend

Enquanto os servicos Python ainda nao tiverem `pyproject.toml` proprio, o
baseline de testes continua sendo executado com o ambiente virtual atual:

```bash
.\.venv\Scripts\python -m pytest
```

Quando cada microservico for migrado para `services/<nome-do-servico>/`, ele
deve declarar seus comandos e dependencias em `pyproject.toml`.

---

## Arquitetura Atual de Pastas (Frontend e Backend)

```text
SURA/
|-- frontend/
|   |-- public/
|   |   |-- favicon.svg
|   |   `-- icons.svg
|   |-- src/
|   |   |-- assets/
|   |   |   |-- hero.png
|   |   |   |-- react.svg
|   |   |   `-- vite.svg
|   |   |-- App.css
|   |   |-- App.tsx
|   |   |-- index.css
|   |   `-- main.tsx
|   |-- .env.example
|   |-- .gitignore
|   |-- eslint.config.js
|   |-- index.html
|   |-- package-lock.json
|   |-- package.json
|   |-- README.md
|   |-- tsconfig.app.json
|   |-- tsconfig.json
|   |-- tsconfig.node.json
|   `-- vite.config.ts
`-- backend/
    |-- assets/
    |   `-- assets.txt.txt
    |-- controller/
    |   `-- controller.txt.txt
    |-- model/
    |   `-- model.txt.txt
    |-- routes/
    |   `-- routes.txt.txt
    |-- services/
    |   `-- services.txt.txt
    |-- tests/
    |   `-- tests.txt.txt
    |-- view/
    |   `-- view.txt.txt
    `-- backend.txt
```
