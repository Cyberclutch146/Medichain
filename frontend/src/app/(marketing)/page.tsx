import { createHash } from 'node:crypto';
import type { Metadata, Viewport } from 'next';
import { ORIGINAL_VALUES, canonicalReport } from '@/lib/specimen';
import { MarketingNav } from '@/components/marketing/MarketingNav';
import { Hero } from '@/components/marketing/Hero';
import { FolderToRecord } from '@/components/marketing/FolderToRecord';
import { HowItWorks } from '@/components/marketing/HowItWorks';
import { TamperTest } from '@/components/marketing/TamperTest';
import { ClinicianBrief } from '@/components/marketing/ClinicianBrief';
import { PrivacyLedger } from '@/components/marketing/PrivacyLedger';
import { Principles } from '@/components/marketing/Principles';
import { ClosingCta } from '@/components/marketing/ClosingCta';
import { MarketingFooter } from '@/components/marketing/MarketingFooter';

const TITLE = 'MediChain — Medical records that can prove themselves';
const DESCRIPTION =
  'MediChain seals every lab report the moment you add it, shows you everyone who opens it, and hands your doctor the whole trend on a single page.';

export const metadata: Metadata = {
  title: TITLE,
  description: DESCRIPTION,
  alternates: { canonical: '/' },
  openGraph: {
    type: 'website',
    siteName: 'MediChain',
    locale: 'en_IN',
    title: TITLE,
    description: DESCRIPTION,
  },
  twitter: { card: 'summary_large_image', title: TITLE, description: DESCRIPTION },
};

export const viewport: Viewport = {
  themeColor: '#0B1416',
};

/** The specimen's sealed fingerprint — real SHA-256 of the canonical report text, computed at build time. */
const SEALED_FINGERPRINT = createHash('sha256').update(canonicalReport(ORIGINAL_VALUES), 'utf8').digest('hex');

export default function LandingPage() {
  return (
    <>
      <a href="#main" className="mk-skip">
        Skip to content
      </a>
      <MarketingNav />
      <main id="main">
        <Hero fingerprint={SEALED_FINGERPRINT} />
        <FolderToRecord />
        <HowItWorks fingerprint={SEALED_FINGERPRINT} />
        <TamperTest sealed={SEALED_FINGERPRINT} />
        <ClinicianBrief />
        <PrivacyLedger fingerprint={SEALED_FINGERPRINT} />
        <Principles />
        <ClosingCta />
      </main>
      <MarketingFooter />
    </>
  );
}
