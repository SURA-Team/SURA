import { cloneElement, isValidElement, useId } from "react";
import type { InputHTMLAttributes, ReactNode } from "react";

export type InputState =
  | "default"
  | "filled"
  | "hover"
  | "focus"
  | "disabled"
  | "success"
  | "info"
  | "warning"
  | "error";

export type InputSize = "large" | "medium";
export type InputStyle = "outline" | "filled";

export type InputProps = Omit<
  InputHTMLAttributes<HTMLInputElement>,
  "size" | "style" | "disabled"
> & {
  state?: InputState;
  size?: InputSize;
  style?: InputStyle;
  disabled?: boolean;
  label?: string;
  helperText?: string;
  leftIcon?: ReactNode;
  rightIcon?: ReactNode;
};

export default function Input(props: InputProps) {
  const {
    state = "default",
    size = "large",
    style = "outline",
    disabled = false,
    label,
    helperText,
    leftIcon,
    rightIcon,
    className,
    id,
    ...restProps
  } = props;

  const generatedId = useId();
  const inputId = id ?? generatedId;
  const helperTextId = helperText ? `${inputId}-helper-text` : undefined;
  const resolvedState = disabled ? "disabled" : state;
  const inputClassName = [
    "input",
    `input--size-${size}`,
    `input--style-${style}`,
    `input--state-${resolvedState}`,
    className,
  ]
    .filter(Boolean)
    .join(" ");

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

  return (
    <div className="input-field">
      {label ? (
        <label className="input-field__label" htmlFor={inputId}>
          {label}
        </label>
      ) : null}
      <div className="input-field__control">
        {renderIcon(leftIcon, "left-icon")}
        <input
          {...restProps}
          aria-describedby={helperTextId}
          aria-invalid={resolvedState === "error" || undefined}
          className={inputClassName}
          disabled={resolvedState === "disabled"}
          id={inputId}
        />
        {renderIcon(rightIcon, "right-icon")}
      </div>
      {helperText ? (
        <span
          className={`input-field__helper input-field__helper--${resolvedState}`}
          id={helperTextId}
        >
          {helperText}
        </span>
      ) : null}
    </div>
  );
}
