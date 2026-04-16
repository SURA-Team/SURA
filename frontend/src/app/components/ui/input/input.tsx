import type { InputHTMLAttributes } from "react";

export type InputSize = "large" | "medium";

export type InputProps = Omit<InputHTMLAttributes<HTMLInputElement>, "size"> & {
  size?: InputSize;
};

export default function Input(props: InputProps) {
  const { size = "large", className, style, ...restProps } = props;
  const classes = ["input", `input--${size}`, className].filter(Boolean).join(" ");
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
