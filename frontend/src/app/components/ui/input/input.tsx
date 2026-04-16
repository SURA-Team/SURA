import type { InputHTMLAttributes } from "react";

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
    ...restProps
  } = props;
  const classes = ["input", `input--${size}`, `input--${variant}`, className]
    .filter(Boolean)
    .join(" ");
  const sizeHeights: Record<InputSize, string> = {
    large: "48px",
    medium: "40px",
  };

  return (
    <input
      {...restProps}
      className={classes}
      style={{ height: sizeHeights[size], ...style }}
    />
  );
}
