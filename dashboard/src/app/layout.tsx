import type { Metadata, Viewport } from "next";
import { Fraunces, Figtree } from "next/font/google";
import "./globals.css";

// ponytail: only 700-normal/600-normal/500-italic are actually used, but
// next/font loads the full weight×style product in one call — splitting
// into two font instances to drop the 3 unused files isn't worth the extra
// CSS variable/theme complexity at this scale.
const fraunces = Fraunces({
  variable: "--font-fraunces",
  subsets: ["latin"],
  weight: ["500", "600", "700"],
  style: ["normal", "italic"],
});

const figtree = Figtree({
  variable: "--font-figtree",
  subsets: ["latin"],
  weight: ["400", "500"],
});

export const metadata: Metadata = {
  title: "WiFall Watch",
  description:
    "Privacy-first WiFi fall detection with an LLM reasoning layer — a caregiver's view of what's happening, without a single camera.",
};

export const viewport: Viewport = {
  themeColor: "#fcf9f5",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html
      lang="en"
      className={`${fraunces.variable} ${figtree.variable} h-full`}
    >
      <body
        className="min-h-full flex flex-col font-sans antialiased"
        suppressHydrationWarning
      >
        {children}
      </body>
    </html>
  );
}
