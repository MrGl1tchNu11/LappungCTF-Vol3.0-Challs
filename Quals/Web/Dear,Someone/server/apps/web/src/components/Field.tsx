import type { InputHTMLAttributes, TextareaHTMLAttributes } from "react";
import { useId } from "react";
import styles from "./Field.module.css";
type Base = {
  label: string;
};
type InputProps = Base & {
  multiline?: false;
} & InputHTMLAttributes<HTMLInputElement>;
type TextareaProps = Base & {
  multiline: true;
} & TextareaHTMLAttributes<HTMLTextAreaElement>;
export function Field(props: InputProps | TextareaProps) {
  const id = useId();
  if (props.multiline) {
    const { label, multiline: _m, ...rest } = props;
    return (
      <div className={styles.field}>
        <label htmlFor={id}>{label}</label>
        <textarea id={id} className={styles.textarea} {...rest} />
      </div>
    );
  }
  const { label, multiline: _m, ...rest } = props;
  return (
    <div className={styles.field}>
      <label htmlFor={id}>{label}</label>
      <input id={id} className={styles.input} {...rest} />
    </div>
  );
}
