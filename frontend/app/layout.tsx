import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "DocuMind AI — Private Document Intelligence Assistant",
  description:
    "100% local, privacy-preserving RAG document intelligence powered by an open-source <4B LLM.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body className="font-sans antialiased overflow-x-hidden">{children}</body>
    </html>
  );
}
