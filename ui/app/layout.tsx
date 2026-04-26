import "./globals.css";
import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Feature Store with Feast",
  description: "Online + offline parity with PIT-correct joins",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
