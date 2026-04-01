# Frontend SURA

## Requisitos atendidos

- Ferramenta de build definida: `Vite`
- Scripts definidos: `dev`, `build` e `preview`
- Variaveis de ambiente padronizadas via arquivo `.env`
- Estrutura de saida configurada em `dist/build`
- Instrucoes de execucao e validacao documentadas

## Scripts

```bash
npm run dev
npm run build
npm run preview
```

## Variaveis de ambiente

Use o arquivo `.env.example` como base para criar o seu `.env`.

```env
VITE_APP_TITLE=SURA Frontend
VITE_API_BASE_URL=http://localhost:8000
VITE_APP_ENV=development
```

## Execucao local

```bash
npm install
npm run dev
```

O ambiente de desenvolvimento sera servido pelo Vite.

## Build e preview

```bash
npm run build
npm run preview
```

O build de producao sera gerado em `dist/build`.

## Validacao da entrega

1. Execute `npm run build`.
2. Confirme que a pasta `dist/build` foi criada.
3. Execute `npm run preview`.
4. Abra a aplicacao em ambiente local e valide a leitura das variaveis `VITE_*` na interface inicial.
