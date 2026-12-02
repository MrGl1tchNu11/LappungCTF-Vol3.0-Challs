import { Icon } from "./Icon";
import styles from "./Avatar.module.css";


export function Avatar({ size, group = false }: { size: "xs" | "sm" | "md" | "lg"; group?: boolean }) {
  return (
    <span className={`${styles.avatar} ${styles[size]}`}>
      <Icon name={group ? "users" : "user"} />
    </span>
  );
}
