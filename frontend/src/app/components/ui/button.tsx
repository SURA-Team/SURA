import type { ButtonHTMLAttributes, MouseEventHandler } from 'react'

type ButtonVariant = 'primary' | 'secondary' | 'danger'

export type ButtonProps = {
  label: string
  loading?: boolean
  variant?: ButtonVariant
} & Pick<
  ButtonHTMLAttributes<HTMLButtonElement>,
  'aria-label' | 'disabled' | 'onClick' | 'type'
>

export function Button({
  label,
  loading = false,
  variant = 'primary',
  disabled = false,
  onClick,
  type = 'button',
  'aria-label': ariaLabel,
}: ButtonProps) {
  const className = `button button--${variant}`
  const isDisabled = disabled || loading

  const handleClick: MouseEventHandler<HTMLButtonElement> = (event) => {
    if (isDisabled) {
      event.preventDefault()
      return
    }

    onClick?.(event)
  }

  return (
    <button
      aria-busy={loading || undefined}
      aria-label={ariaLabel}
      className={className}
      disabled={isDisabled}
      onClick={handleClick}
      type={type}
    >
      {label}
      {loading ? <span>Carregando...</span> : null}
    </button>
  )
}
