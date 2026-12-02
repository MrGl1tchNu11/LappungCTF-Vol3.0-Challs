import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "ApaaKabaar",
  description: "Ngobrol dengan kontak dan grup Anda.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="id">
      <body>{children}</body>
    </html>
  );
}
