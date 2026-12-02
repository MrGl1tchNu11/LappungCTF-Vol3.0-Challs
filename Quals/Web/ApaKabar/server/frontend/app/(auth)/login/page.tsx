import type { Metadata } from "next";
import { AuthForm } from "../AuthForm";

export const metadata: Metadata = { title: "Masuk · ApaaKabaar" };

export default function LoginPage() {
  return <AuthForm mode="login" />;
}
