import type { ReactNode } from 'react';
import { IBM_Plex_Mono, IBM_Plex_Sans, Source_Serif_4 } from 'next/font/google';
import { MotionProvider } from '@/components/marketing/MotionProvider';
import './marketing.css';

/*
 * Marketing typography — the blueprint's original editorial stack, used for the public site:
 *   Source Serif 4 (optical sizes) carries the voice; IBM Plex Sans the explanation;
 *   IBM Plex Mono only for real fingerprints and dates. The patient app keeps its own UI type.
 */
const display = Source_Serif_4({
  subsets: ['latin'],
  style: ['normal', 'italic'],
  axes: ['opsz'],
  variable: '--font-display',
  display: 'swap',
});

const text = IBM_Plex_Sans({
  subsets: ['latin'],
  weight: ['400', '500', '600'],
  variable: '--font-text',
  display: 'swap',
});

const code = IBM_Plex_Mono({
  subsets: ['latin'],
  weight: ['400', '500'],
  variable: '--font-code',
  display: 'swap',
});

// Runs during HTML parsing, before first paint: marks the document as JS-capable so scroll
// reveals may start hidden. Without JavaScript, nothing is ever hidden.
const JS_FLAG = "document.documentElement.classList.add('js')";

export default function MarketingLayout({ children }: { children: ReactNode }) {
  return (
    <div className={`mk ${display.variable} ${text.variable} ${code.variable}`}>
      <script dangerouslySetInnerHTML={{ __html: JS_FLAG }} />
      <MotionProvider>{children}</MotionProvider>
    </div>
  );
}
