import type { Metadata } from "next";
import "./globals.css";

const siteUrl = process.env.NEXT_PUBLIC_SITE_URL;

export const metadata: Metadata = {
  // Unset → Next.js falls back to the deploy URL itself (never a hard-coded localhost).
  ...(siteUrl ? { metadataBase: new URL(siteUrl) } : {}),
  title: "MediChain AI — Health Record Vault",
  description: "Provably authentic health records and longitudinal biomarker intelligence.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    // The marketing layout adds `js` to <html> before hydration (progressive-enhancement flag).
    <html lang="en" suppressHydrationWarning>
      <body className="min-h-screen bg-paper text-ink antialiased selection:bg-verdigris/20">
        {children}
      </body>
    </html>
  );
}
