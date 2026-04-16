import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "FinBot — FinSolve Internal Assistant",
  description: "AI-powered internal Q&A assistant with role-based access control",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
