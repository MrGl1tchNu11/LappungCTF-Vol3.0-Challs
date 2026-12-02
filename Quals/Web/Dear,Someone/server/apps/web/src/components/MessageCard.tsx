import { Link } from "react-router-dom";
import styles from "./MessageCard.module.css";
export function MessageCard({
  id,
  recipient,
  text,
}: {
  id: string;
  recipient: string;
  text: string;
}) {
  return (
    <Link to={`/m/${id}`} className={styles.card}>
      <span className={styles.open}>
        Dear <span className={styles.name}>{recipient}</span>,
      </span>
      <p className={styles.text}>{text}</p>
    </Link>
  );
}
