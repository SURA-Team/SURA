import { cloneElement, isValidElement, useId } from "react";
import type { InputHTMLAttributes, ReactElement, ReactNode } from "react";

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
  rightAction?: ReactNode;
};

const INPUT_BASE_CLASS = "input";
const INPUT_FIELD_CLASS = "input-field";
const INPUT_LABEL_CLASS = "input-field__label";
const INPUT_CONTROL_CLASS = "input-field__control";
const INPUT_HELPER_CLASS = "input-field__helper";
const INPUT_ICON_CLASS = "input-field__icon";
type DecorativeIconProps = {
  "aria-hidden"?: "true";
  "data-testid"?: string;
};

function buildInputClassName(
  size: InputSize,
  style: InputStyle,
  state: InputState,
  className?: string,
) {
  return [
    INPUT_BASE_CLASS,
    `${INPUT_BASE_CLASS}--size-${size}`,
    `${INPUT_BASE_CLASS}--style-${style}`,
    `${INPUT_BASE_CLASS}--state-${state}`,
    className,
  ]
    .filter(Boolean)
    .join(" ");
}

function renderDecorativeIcon(icon: ReactNode, testId: string) {
  if (!icon) {
    return null;
  }

  if (!isValidElement(icon)) {
    return (
      <span aria-hidden="true" data-testid={testId}>
        {icon}
      </span>
    );
  }

  const iconElement = icon as ReactElement<DecorativeIconProps>;

  if (typeof iconElement.type === "string") {
    return cloneElement(iconElement, {
      "aria-hidden": "true",
      "data-testid": iconElement.props["data-testid"] ?? testId,
    });
  }

  const componentType = iconElement.type;
  const isFunctionComponent =
    typeof componentType === "function" &&
    !("prototype" in componentType && componentType.prototype?.isReactComponent);

  if (isFunctionComponent) {
    const renderFunction = componentType as (
      props: DecorativeIconProps,
    ) => ReactNode;
    const maybeRenderedIcon = renderFunction(iconElement.props);

    if (isValidElement(maybeRenderedIcon)) {
      const renderedIcon = maybeRenderedIcon as ReactElement<DecorativeIconProps>;

      return cloneElement(renderedIcon, {
        "aria-hidden": "true",
        "data-testid": renderedIcon.props["data-testid"] ?? testId,
      });
    }
  }

  return cloneElement(iconElement, {
    "aria-hidden": "true",
    "data-testid":
      iconElement.props["data-testid"] ?? testId,
  });
}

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
    rightAction,
    className,
    id,
    ...restProps
  } = props;

  const generatedId = useId();
  const inputId = id ?? generatedId;
  const helperTextId = helperText ? `${inputId}-helper-text` : undefined;
  const resolvedState = disabled ? "disabled" : state;
  const inputClassName = buildInputClassName(
    size,
    style,
    resolvedState,
    className,
  );
  const helperClassName = `${INPUT_HELPER_CLASS} ${INPUT_HELPER_CLASS}--${resolvedState}`;

  return (
    <div className={INPUT_FIELD_CLASS}>
      {label ? (
        <label className={INPUT_LABEL_CLASS} htmlFor={inputId}>
          {label}
        </label>
      ) : null}
      <div className={INPUT_CONTROL_CLASS}>
        {leftIcon ? (
          <span className={`${INPUT_ICON_CLASS} ${INPUT_ICON_CLASS}--left`}>
            {renderDecorativeIcon(leftIcon, "left-icon")}
          </span>
        ) : null}
        <input
          {...restProps}
          aria-describedby={helperTextId}
          aria-invalid={resolvedState === "error" || undefined}
          className={inputClassName}
          disabled={resolvedState === "disabled"}
          id={inputId}
        />
        {rightIcon ? (
          <span className={`${INPUT_ICON_CLASS} ${INPUT_ICON_CLASS}--right`}>
            {renderDecorativeIcon(rightIcon, "right-icon")}
          </span>
        ) : null}
        {rightAction ? (
          <span
            className={`${INPUT_ICON_CLASS} ${INPUT_ICON_CLASS}--right ${INPUT_ICON_CLASS}--interactive`}
          >
            {rightAction}
          </span>
        ) : null}
      </div>
      {helperText ? (
        <span className={helperClassName} id={helperTextId}>
          {helperText}
        </span>
      ) : null}
    </div>
  );
}
