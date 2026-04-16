import { cloneElement, isValidElement, useId, useState } from "react";
import type {
  InputHTMLAttributes,
  ReactNode,
  MouseEventHandler,
} from "react";

export type InputSize = "large" | "medium";
export type InputVariant =
  | "default"
  | "filled"
  | "success"
  | "info"
  | "warning"
  | "error";

export type InputProps = Omit<InputHTMLAttributes<HTMLInputElement>, "size"> & {
  size?: InputSize;
  variant?: InputVariant;
  loading?: boolean;
  label?: string;
  helperText?: string;
  leftIcon?: ReactNode;
  rightIcon?: ReactNode;
};

export default function Input(props: InputProps) {
  const {
    size = "large",
    variant = "default",
    loading = false,
    label,
    helperText,
    leftIcon,
    rightIcon,
    className,
    style,
    disabled = false,
    onMouseEnter,
    onMouseLeave,
    id,
    ...restProps
  } = props;
  const [isHovered, setIsHovered] = useState(false);
  const generatedId = useId();
  const inputId = id ?? generatedId;
  const helperTextId = helperText ? `${inputId}-helper-text` : undefined;
  const stateClasses = disabled ? ["input--disabled"] : [`input--${variant}`];
  const classes = ["input", `input--${size}`, ...stateClasses, className]
    .concat(isHovered ? ["input--hover"] : [])
    .filter(Boolean)
    .join(" ");
  const sizeHeights: Record<InputSize, string> = {
    large: "48px",
    medium: "40px",
  };

  const handleMouseEnter: MouseEventHandler<HTMLInputElement> = (event) => {
    setIsHovered(true);
    onMouseEnter?.(event);
  };

  const handleMouseLeave: MouseEventHandler<HTMLInputElement> = (event) => {
    setIsHovered(false);
    onMouseLeave?.(event);
  };

  const renderIcon = (icon: ReactNode, testId: string) => {
    if (!icon) {
      return null;
    }

    if (isValidElement(icon)) {
      const resolvedIcon =
        typeof icon.type === "function" ? icon.type(icon.props) : icon;

      if (isValidElement(resolvedIcon)) {
        return cloneElement(resolvedIcon, {
          "aria-hidden": "true",
          "data-testid":
            (resolvedIcon.props as { "data-testid"?: string })["data-testid"] ??
            testId,
        });
      }
    }

    return (
      <span aria-hidden="true" data-testid={testId}>
        {icon}
      </span>
    );
  };

  const inputElement = (
    <input
      {...restProps}
      aria-describedby={helperTextId}
      aria-busy={loading || undefined}
      aria-invalid={variant === "error" || undefined}
      className={classes}
      disabled={disabled}
      id={inputId}
      onMouseEnter={handleMouseEnter}
      onMouseLeave={handleMouseLeave}
      style={{ height: sizeHeights[size], ...style }}
    />
  );

  return (
    <div>
      {label ? <label htmlFor={inputId}>{label}</label> : null}
      <div>
        {renderIcon(leftIcon, "left-icon")}
        {inputElement}
        {renderIcon(rightIcon, "right-icon")}
      </div>
      {helperText ? <span id={helperTextId}>{helperText}</span> : null}
    </div>
  );
}
