import { useState } from 'react'
import type {
  ButtonHTMLAttributes,
  FocusEventHandler,
  MouseEventHandler,
} from 'react'

type ButtonVariant =
  | 'primary'
  | 'secondary'
  | 'ghost'
  | 'success'
  | 'danger'
  | 'warning'
  | 'info'
type ButtonSize = 'giant' | 'large' | 'medium' | 'small' | 'tiny'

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
  const [isPressed, setIsPressed] = useState(false)
  const variantClassName = variant === 'primary' ? 'button--primary' : `button--${variant}`
  const className = [
    'button',
    variantClassName,
    `button--${size}`,
    isPressed ? 'button--active' : '',
  ]
    .filter(Boolean)
    .join(' ')
  const isDisabled = disabled || loading

  const handleClick: MouseEventHandler<HTMLButtonElement> = (event) => {
    if (isDisabled) {
      event.preventDefault()
      return
    }

    onClick?.(event)
  }

  const handleMouseDown: MouseEventHandler<HTMLButtonElement> = (event) => {
    if (!isDisabled) {
      setIsPressed(true)
    }

    onMouseDown?.(event)
  }

  const handleMouseUp: MouseEventHandler<HTMLButtonElement> = (event) => {
    setIsPressed(false)
    onMouseUp?.(event)
  }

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
