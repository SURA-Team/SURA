# Frontend SURA

## Visao geral

Aplicacao frontend em `React + Vite + TypeScript` com tema global, componente reutilizavel de botao, testes automatizados e documentacao visual em Storybook.

## Requisitos atendidos

- Ferramenta de build definida: `Vite`
- Scripts de execucao, build, preview, teste e documentacao configurados
- Variaveis de ambiente padronizadas via arquivo `.env`
- Estrutura de saida configurada em `dist/build`
- Componente `Button` reutilizavel com variantes, tamanhos, estados e acessibilidade
- Suite de testes com `Vitest` e `Testing Library`
- Documentacao de componente em `Storybook`

## Scripts

```bash
npm run dev
npm run build
npm run preview
npm test
npm run test:watch
npm run storybook
npm run build-storybook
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

## Testes

```bash
npm test
```

Os testes cobrem o contrato principal do componente de botao:

- renderizacao do `label`
- clique com `onClick`
- estados `disabled` e `loading`
- acessibilidade com `aria-label`, foco e `aria-busy`
- variantes visuais
- tamanhos do tema

## Storybook

Para abrir a documentacao local:

```bash
npm run storybook
```

Para gerar a versao estatica:

```bash
npm run build-storybook
```

A saida sera criada em `storybook-static`.

## Componente Button

Arquivo principal: `src/app/components/ui/button.tsx`

### Props suportadas

- `label`
- `variant`
- `size`
- `type`
- `disabled`
- `loading`
- `aria-label`
- `onClick`

### Variantes disponiveis

- `primary`
- `secondary`
- `ghost`
- `success`
- `danger`
- `warning`
- `info`

### Tamanhos disponiveis

- `giant`
- `large`
- `medium`
- `small`
- `tiny`

### Exemplo de uso

```tsx
import { Button } from './src/app/components/ui/button'

export function Example() {
  return (
    <Button
      label="Salvar alteracoes"
      variant="secondary"
      size="large"
      type="submit"
      aria-label="Salvar alteracoes do formulario"
      onClick={() => console.log('Botao clicado')}
    />
  )
}
```

## Validacao da entrega

1. Execute `npm test`.
2. Execute `npm run build`.
3. Execute `npm run build-storybook`.
4. Confirme a geracao de `dist/build`.
5. Confirme a geracao de `storybook-static`.
