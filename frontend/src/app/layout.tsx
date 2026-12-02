import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Story Council Academy — How AI Writes Stories",
  description:
    "Gamified 5-Head Story Transformer & LLMs Unplugged interactive playground for students.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className="font-sans antialiased selection:bg-amber-200 selection:text-slate-900">
        {children}
      </body>
    </html>
  );
}
