import type { ReactNode } from "react";
import { Link } from "react-router-dom";
import styles from "./Layout.module.css";
type NavKey = "submit" | "browse" | "history" | "support";
const NAV: ReadonlyArray<{
  key: NavKey;
  label: string;
  href: string;
}> = [
  { key: "submit", label: "Submit", href: "/submit" },
  { key: "browse", label: "Browse", href: "/browse" },
  { key: "history", label: "History", href: "/history" },
  { key: "support", label: "Support", href: "/support" },
];
export function Layout({
  active,
  children,
}: {
  active?: NavKey;
  children: ReactNode;
}) {
  return (
    <>
      <div className={styles.announce}>
        a little place to say what you never sent 🎉
      </div>
      <header className={styles.navbar}>
        <div className={styles.navInner}>
          <Link className={styles.logo} to="/">
            Dear Someone
          </Link>
          <nav className={styles.links}>
            {NAV.map((item) => (
              <Link
                key={item.key}
                to={item.href}
                className={item.key === active ? styles.active : undefined}
              >
                {item.label}
              </Link>
            ))}
          </nav>
        </div>
      </header>
      <main className={styles.main}>{children}</main>
    </>
  );
}
