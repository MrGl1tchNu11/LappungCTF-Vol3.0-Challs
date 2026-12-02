import type { ButtonHTMLAttributes } from "react";
import styles from "./Button.module.css";
type Props = ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: "primary" | "secondary";
  fullWidth?: boolean;
};
export function Button({
  variant = "primary",
  fullWidth,
  className,
  ...rest
}: Props) {
  const classes = [
    styles.btn,
    styles[variant],
    fullWidth ? styles.full : "",
    className,
  ]
    .filter(Boolean)
    .join(" ");
  return <button className={classes} {...rest} />;
}
