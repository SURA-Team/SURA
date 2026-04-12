import { useState } from 'react'
import type {
  ButtonHTMLAttributes,
  FocusEventHandler,
  MouseEventHandler,
} from 'react'

// Variantes possíveis do botão
type ButtonVariant =
  | 'primary'
  | 'secondary'
  | 'ghost'
  | 'success'
  | 'danger'
  | 'warning'
  | 'info'

// Tamanhos possíveis do botão
type ButtonSize = 'giant' | 'large' | 'medium' | 'small' | 'tiny'

// Props do componente Button
export type ButtonProps = {
  label: string
  loading?: boolean
  variant?: ButtonVariant
  size?: ButtonSize
} & Pick<
  ButtonHTMLAttributes<HTMLButtonElement>,
  'aria-label' | 'disabled' | 'onBlur' | 'onClick' | 'onMouseDown' | 'onMouseUp' | 'type'
>

export function Button({
  label,
  loading = false,
  variant = 'primary',
  size = 'medium',
  disabled = false,
  onClick,
  onBlur,
  onMouseDown,
  onMouseUp,
  type = 'button',
  'aria-label': ariaLabel,
}: ButtonProps) {
  // Estado interno que indica se o botão está pressionado
  const [isPressed, setIsPressed] = useState(false)

  // Define a classe de variante, tratando o caso padrão de 'primary'
  const variantClassName = variant === 'primary' ? 'button--primary' : `button--${variant}`

  // Monta a lista de classes CSS do botão
  const className = [
    'button',
    variantClassName,
    `button--${size}`,
    isPressed ? 'button--active' : '',
  ]
    .filter(Boolean)
    .join(' ')

  const isDisabled = disabled || loading

  // Intercepta clique para evitar ação quando estiver desabilitado
  const handleClick: MouseEventHandler<HTMLButtonElement> = (event) => {
    if (isDisabled) {
      event.preventDefault()
      return
    }

    onClick?.(event)
  }

  // Marca o botão como pressionado ao apertar o mouse
  const handleMouseDown: MouseEventHandler<HTMLButtonElement> = (event) => {
    if (!isDisabled) {
      setIsPressed(true)
    }

    onMouseDown?.(event)
  }

  // Remove o estado de pressionado ao soltar o mouse
  const handleMouseUp: MouseEventHandler<HTMLButtonElement> = (event) => {
    setIsPressed(false)
    onMouseUp?.(event)
  }

  // Garante que o estado de pressionado seja removido ao tirar o foco
  const handleBlur: FocusEventHandler<HTMLButtonElement> = (event) => {
    setIsPressed(false)
    onBlur?.(event)
  }

  return (
    <button
      aria-busy={loading || undefined}
      aria-label={ariaLabel}
      className={className}
      disabled={isDisabled}
      onBlur={handleBlur}
      onClick={handleClick}
      onMouseDown={handleMouseDown}
      onMouseUp={handleMouseUp}
      type={type}
    >
      <span>{label}</span>
      {loading ? <span aria-hidden="true">Carregando...</span> : null}
    </button>
  )
}
