import { useState } from "react";
import type {
  InputHTMLAttributes,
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
};

export default function Input(props: InputProps) {
  const {
    size = "large",
    variant = "default",
    className,
    style,
    disabled = false,
    onMouseEnter,
    onMouseLeave,
    ...restProps
  } = props;
  const [isHovered, setIsHovered] = useState(false);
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

  return (
    <input
      {...restProps}
      className={classes}
      disabled={disabled}
      onMouseEnter={handleMouseEnter}
      onMouseLeave={handleMouseLeave}
      style={{ height: sizeHeights[size], ...style }}
    />
  );
}
