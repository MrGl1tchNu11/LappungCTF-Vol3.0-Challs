import { Icon } from "@/components/ui/Icon";
import type { Receipt } from "@/lib/api";
import styles from "./Ticks.module.css";

const labels = { sent: "Terkirim", delivered: "Diterima", read: "Dibaca" };


export function Ticks({ messageId, receipt }: { messageId: number; receipt: Receipt }) {
  let status: keyof typeof labels = "sent";
  if (messageId <= receipt.readId) status = "read";
  else if (messageId <= receipt.deliveredId) status = "delivered";
  return (
    <span className={status === "read" ? `${styles.ticks} ${styles.read}` : styles.ticks} role="img" aria-label={labels[status]}>
      <Icon name={status === "sent" ? "check" : "check-check"} />
    </span>
  );
}
