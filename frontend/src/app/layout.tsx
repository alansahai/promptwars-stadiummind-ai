import type { Metadata, Viewport } from "next";
import { Inter, JetBrains_Mono } from "next/font/google";
import "./globals.css";

const inter = Inter({ subsets: ["latin"], variable: "--font-sans" });
const mono = JetBrains_Mono({ subsets: ["latin"], variable: "--font-mono" });

export const metadata: Metadata = {
  title: {
    default: "StadiumMind AI — FIFA World Cup 2026 Operations",
    template: "%s · StadiumMind AI",
  },
  description:
    "AI Operating System for FIFA World Cup 2026 smart stadium operations: crowd intelligence, navigation, emergency response and fan experience.",
  manifest: "/manifest.webmanifest",
  applicationName: "StadiumMind AI",
};

export const viewport: Viewport = {
  themeColor: "#0a0f1c",
  width: "device-width",
  initialScale: 1,
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className="dark">
      <body className={`${inter.variable} ${mono.variable} font-sans`}>
        <a href="#main" className="skip-link">
          Skip to main content
        </a>
        {children}
      </body>
    </html>
  );
}
