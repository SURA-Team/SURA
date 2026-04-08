import type { Meta, StoryObj } from '@storybook/react-vite'

import { Button } from './button'

// Define os metadados da story para Storybook
const meta = {
  title: 'UI/Button', // caminho e nome exibido no painel do Storybook
  component: Button, // componente principal dessa coleção de stories
  tags: ['autodocs'], // habilita geração automática de documentação
  args: {
    // valores padrão para os controles da story Playground
    label: 'Salvar alteracoes',
    variant: 'primary',
    size: 'medium',
    type: 'button',
    disabled: false,
    loading: false,
  },
  argTypes: {
    // configuração dos controles e da documentação para cada prop
    label: {
      control: 'text',
      description: 'Texto visivel do botao.',
    },
    variant: {
      control: 'select',
      options: ['primary', 'secondary', 'ghost', 'success', 'danger', 'warning', 'info'],
      description: 'Define a variacao visual conforme o tema.',
    },
    size: {
      control: 'select',
      options: ['giant', 'large', 'medium', 'small', 'tiny'],
      description: 'Define altura e tipografia do botao.',
    },
    type: {
      control: 'radio',
      options: ['button', 'submit', 'reset'],
      description: 'Atributo nativo HTML do botao.',
    },
    disabled: {
      control: 'boolean',
      description: 'Desabilita interacao e aplica estilo de estado inativo.',
    },
    loading: {
      control: 'boolean',
      description: 'Desabilita o botao e exibe indicador de carregamento.',
    },
    'aria-label': {
      control: 'text',
      description: 'Nome acessivel alternativo quando o label visual nao basta.',
    },
    onClick: {
      action: 'clicked', // ação simulada no painel de actions do Storybook
      description: 'Evento disparado ao clicar no botao.',
    },
    onBlur: {
      table: {
        disable: true, // remove do painel de props/documentação
      },
    },
    onMouseDown: {
      table: {
        disable: true,
      },
    },
    onMouseUp: {
      table: {
        disable: true,
      },
    },
  },
  parameters: {
    docs: {
      description: {
        component:
          'Componente de botao reutilizavel com variantes semanticas, tamanhos do tema, estados interativos e suporte basico de acessibilidade.',
      },
    },
  },
} satisfies Meta<typeof Button>

export default meta

type Story = StoryObj<typeof meta>

// Story padrão que usa os args definidos em meta
export const Playground: Story = {}

// Story que demonstra todas as variantes visuais do botão
export const Variants: Story = {
  render: () => (
    <div
      style={{
        display: 'grid',
        gridTemplateColumns: 'repeat(3, minmax(0, max-content))',
        gap: '1rem',
        alignItems: 'center',
      }}
    >
      <Button label="Primary" variant="primary" />
      <Button label="Secondary" variant="secondary" />
      <Button label="Ghost" variant="ghost" />
      <Button label="Success" variant="success" />
      <Button label="Danger" variant="danger" />
      <Button label="Warning" variant="warning" />
      <Button label="Info" variant="info" />
    </div>
  ),
  parameters: {
    controls: { disable: true }, // desabilita controles para essa story
    docs: {
      description: {
        story: 'Mostra todas as variantes visuais disponiveis no componente.',
      },
    },
  },
}

// Story que mostra os diferentes tamanhos de botão
export const Sizes: Story = {
  render: () => (
    <div style={{ display: 'flex', gap: '1rem', alignItems: 'center', flexWrap: 'wrap' }}>
      <Button label="Giant" size="giant" />
      <Button label="Large" size="large" />
      <Button label="Medium" size="medium" />
      <Button label="Small" size="small" />
      <Button label="Tiny" size="tiny" />
    </div>
  ),
  parameters: {
    controls: { disable: true },
  },
}

// Story que apresenta estados especiais do botão
export const States: Story = {
  render: () => (
    <div style={{ display: 'flex', gap: '1rem', alignItems: 'center', flexWrap: 'wrap' }}>
      <Button label="Default" />
      <Button label="Loading" loading />
      <Button label="Primary disabled" disabled />
      <Button label="Secondary disabled" disabled variant="secondary" />
      <Button label="Ghost disabled" disabled variant="ghost" />
    </div>
  ),
  parameters: {
    controls: { disable: true },
    docs: {
      description: {
        story:
          'Documenta estados comuns do componente, incluindo o comportamento de disabled por variante e loading com aria-busy.',
      },
    },
  },
}

// Story que demonstra uso de acessibilidade com aria-label
export const Accessibility: Story = {
  args: {
    label: '+',
    'aria-label': 'Adicionar item',
  },
  parameters: {
    docs: {
      description: {
        story:
          'Exemplo de uso com aria-label para manter um nome acessivel claro quando o conteudo visual e reduzido.',
      },
    },
  },
}
