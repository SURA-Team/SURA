import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'

import { Button } from './button'

describe('Button', () => {
  it('renderiza o label informado', () => {
    render(<Button label="Salvar" />)

    expect(
      screen.getByRole('button', {
        name: 'Salvar',
      }),
    ).toBeInTheDocument()
  })

  it('dispara onClick quando clicado', async () => {
    const user = userEvent.setup()
    const handleClick = vi.fn()

    render(<Button label="Enviar" onClick={handleClick} />)

    await user.click(screen.getByRole('button', { name: 'Enviar' }))

    expect(handleClick).toHaveBeenCalledTimes(1)
  })

  it('respeita o estado disabled e impede clique', async () => {
    const user = userEvent.setup()
    const handleClick = vi.fn()

    render(<Button label="Excluir" disabled onClick={handleClick} />)

    const button = screen.getByRole('button', { name: 'Excluir' })

    expect(button).toBeDisabled()

    await user.click(button)

    expect(handleClick).not.toHaveBeenCalled()
  })

  it('usa type="button" como padrao', () => {
    render(<Button label="Voltar" />)

    expect(screen.getByRole('button', { name: 'Voltar' })).toHaveAttribute(
      'type',
      'button',
    )
  })

  it('permite sobrescrever o atributo type', () => {
    render(<Button label="Confirmar" type="submit" />)

    expect(screen.getByRole('button', { name: 'Confirmar' })).toHaveAttribute(
      'type',
      'submit',
    )
  })

  it.each([
    ['primary', 'button--primary'],
    ['secondary', 'button--secondary'],
    ['ghost', 'button--ghost'],
    ['success', 'button--success'],
    ['danger', 'button--danger'],
    ['warning', 'button--warning'],
    ['info', 'button--info'],
  ] as const)(
    'aplica a variacao visual %s',
    (variant, expectedClassName) => {
      render(<Button label={`Acao ${variant}`} variant={variant} />)

      expect(
        screen.getByRole('button', { name: `Acao ${variant}` }),
      ).toHaveClass(expectedClassName)
    },
  )

  it.each([
    ['giant', 'button--giant'],
    ['large', 'button--large'],
    ['medium', 'button--medium'],
    ['small', 'button--small'],
    ['tiny', 'button--tiny'],
  ] as const)('aplica a escala visual %s', (size, expectedClassName) => {
    render(<Button label={`Tamanho ${size}`} size={size} />)

    expect(
      screen.getByRole('button', { name: `Tamanho ${size}` }),
    ).toHaveClass(expectedClassName)
  })

  it('expoe estado loading com desabilitacao e indicador acessivel', () => {
    render(<Button label="Salvar" loading />)

    const button = screen.getByRole('button', { name: 'Salvar' })

    expect(button).toBeDisabled()
    expect(button).toHaveAttribute('aria-busy', 'true')
    expect(screen.getByText('Carregando...')).toBeInTheDocument()
  })

  it('prioriza aria-label quando informado para acessibilidade', () => {
    render(<Button label="+" aria-label="Adicionar item" />)

    expect(
      screen.getByRole('button', {
        name: 'Adicionar item',
      }),
    ).toBeInTheDocument()
  })

  it('recebe foco por teclado', async () => {
    const user = userEvent.setup()

    render(<Button label="Acessar" />)

    await user.tab()

    expect(screen.getByRole('button', { name: 'Acessar' })).toHaveFocus()
  })

  it('mantem uma classe de estado interativo para active', async () => {
    const user = userEvent.setup()

    render(<Button label="Pressionar" />)

    const button = screen.getByRole('button', { name: 'Pressionar' })

    await user.pointer([
      {
        keys: '[MouseLeft>]',
        target: button,
      },
    ])

    expect(button).toHaveClass('button--active')
  })
})
