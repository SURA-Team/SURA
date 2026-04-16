import type { Meta, StoryObj } from '@storybook/react-vite'

import Input from './input'

function StarIcon() {
  return (
    <span
      style={{
        color: 'var(--color-text-muted)',
        display: 'inline-flex',
        alignItems: 'center',
        justifyContent: 'center',
      }}
    >
      ☆
    </span>
  )
}

function ChevronIcon() {
  return (
    <span
      style={{
        color: 'var(--color-text-muted)',
        display: 'inline-flex',
        alignItems: 'center',
        justifyContent: 'center',
      }}
    >
      ⌄
    </span>
  )
}

const meta = {
  title: 'UI/Input',
  component: Input,
  tags: ['autodocs'],
  args: {
    size: 'large',
    variant: 'default',
    label: 'Label',
    helperText: 'Helper text',
    placeholder: 'Placeholder',
    disabled: false,
    loading: false,
  },
  argTypes: {
    size: {
      control: 'select',
      options: ['large', 'medium'],
      description: 'Define a altura do campo conforme o design system.',
    },
    variant: {
      control: 'select',
      options: ['default', 'filled', 'success', 'info', 'warning', 'error'],
      description: 'Define a variacao visual do input.',
    },
    label: {
      control: 'text',
      description: 'Texto exibido acima do campo.',
    },
    helperText: {
      control: 'text',
      description: 'Texto de apoio exibido abaixo do campo.',
    },
    placeholder: {
      control: 'text',
      description: 'Placeholder do input nativo.',
    },
    disabled: {
      control: 'boolean',
      description: 'Bloqueia interacao e aplica estado visual desabilitado.',
    },
    loading: {
      control: 'boolean',
      description: 'Expone aria-busy para estados de carregamento.',
    },
    leftIcon: {
      table: {
        disable: true,
      },
    },
    rightIcon: {
      table: {
        disable: true,
      },
    },
    onChange: {
      action: 'changed',
    },
    onMouseEnter: {
      table: {
        disable: true,
      },
    },
    onMouseLeave: {
      table: {
        disable: true,
      },
    },
  },
  parameters: {
    docs: {
      description: {
        component:
          'Campo de entrada com tamanhos, variantes semanticas, suporte a label, helper text e icones decorativos.',
      },
    },
  },
} satisfies Meta<typeof Input>

export default meta

type Story = StoryObj<typeof meta>

export const Playground: Story = {
  args: {
    leftIcon: <StarIcon />,
    rightIcon: <ChevronIcon />,
  },
}

export const Sizes: Story = {
  render: () => (
    <div style={{ display: 'grid', gap: '1rem', maxWidth: '26rem' }}>
      <Input
        helperText="Large helper text"
        label="Large"
        leftIcon={<StarIcon />}
        placeholder="Placeholder"
        rightIcon={<ChevronIcon />}
        size="large"
      />
      <Input
        helperText="Medium helper text"
        label="Medium"
        leftIcon={<StarIcon />}
        placeholder="Placeholder"
        rightIcon={<ChevronIcon />}
        size="medium"
      />
    </div>
  ),
  parameters: {
    controls: { disable: true },
  },
}

export const Variants: Story = {
  render: () => (
    <div style={{ display: 'grid', gap: '1rem', maxWidth: '26rem' }}>
      <Input helperText="Helper text" label="Default" placeholder="Placeholder" variant="default" />
      <Input helperText="Helper text" label="Filled" placeholder="Placeholder" variant="filled" />
      <Input helperText="Success text" label="Success" placeholder="Placeholder" variant="success" />
      <Input helperText="Info text" label="Info" placeholder="Placeholder" variant="info" />
      <Input helperText="Warning text" label="Warning" placeholder="Placeholder" variant="warning" />
      <Input helperText="Error text" label="Error" placeholder="Placeholder" variant="error" />
      <Input disabled helperText="Helper text" label="Disabled" placeholder="Placeholder" />
    </div>
  ),
  parameters: {
    controls: { disable: true },
  },
}

export const WithIcons: Story = {
  render: () => (
    <div style={{ display: 'grid', gap: '1rem', maxWidth: '26rem' }}>
      <Input
        helperText="Com icones dos dois lados"
        label="Dual icons"
        leftIcon={<StarIcon />}
        placeholder="Placeholder"
        rightIcon={<ChevronIcon />}
      />
      <Input
        helperText="Somente icone esquerdo"
        label="Left icon"
        leftIcon={<StarIcon />}
        placeholder="Placeholder"
      />
      <Input
        helperText="Somente icone direito"
        label="Right icon"
        placeholder="Placeholder"
        rightIcon={<ChevronIcon />}
      />
    </div>
  ),
  parameters: {
    controls: { disable: true },
  },
}
