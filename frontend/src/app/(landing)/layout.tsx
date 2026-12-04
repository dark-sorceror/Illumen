import type { Metadata } from "next";
import localFont from "next/font/local";
import "./globals.css";

// The landing's own root layout; the chat at /chat/ has another. Sora draws
// the wordmark and the headings. It ships with the page, so nothing is
// fetched at build or run time.
const sora = localFont({
  src: "./fonts/Sora-Variable.woff2",
  weight: "100 800",
  variable: "--font-sora",
  display: "swap",
});

export const metadata: Metadata = {
  title: "illumen",
  description:
    "Everything your AI reads, as one object: what's in it, what each answer drew on, and what got dropped. Then shape it.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className={sora.variable}>
      <body>{children}</body>
    </html>
  );
}
