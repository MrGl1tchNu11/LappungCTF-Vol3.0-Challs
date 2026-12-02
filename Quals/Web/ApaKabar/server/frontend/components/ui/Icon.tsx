import styles from "./Icon.module.css";

type IconName =
  | "chat"
  | "chat-plus"
  | "user"
  | "users"
  | "user-plus"
  | "search"
  | "arrow-left"
  | "send"
  | "logout"
  | "check"
  | "check-check"
  | "bulb"
  | "trash"
  | "ban";


export function Icon({ name }: { name: IconName }) {
  return (
    <svg className={styles.icon} aria-hidden="true" focusable="false">
      <use href={`/icons.svg#i-${name}`} />
    </svg>
  );
}
