import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "REA v2 Ultimate · Powered by AnkitCoder",
  description:
    "Claude Code–style autonomous website intelligence, reverse engineering orchestration, MCP, and reconstruction.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className="dark">
      <body className="min-h-screen antialiased">{children}</body>
    </html>
  );
}
