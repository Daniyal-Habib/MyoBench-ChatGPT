import "@fontsource-variable/inter/index.css";
import "@fontsource-variable/geist-mono/index.css";
import "./globals.css";
import type { ReactNode } from "react";
export const metadata = {
  title: "MyoBench • Research workbench",
  description:
    "Retrospective scientific workbench for muscular dystrophy research.",
};
export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
