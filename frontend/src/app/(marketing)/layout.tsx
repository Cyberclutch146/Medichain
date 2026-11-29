import type { ReactNode } from 'react';
import { MotionProvider } from '@/components/marketing/MotionProvider';
import { editorialFonts } from '../fonts';
import './marketing.css';

// Runs during HTML parsing, before first paint: marks the document as JS-capable so scroll
// reveals may start hidden. Without JavaScript, nothing is ever hidden.
const JS_FLAG = "document.documentElement.classList.add('js')";

export default function MarketingLayout({ children }: { children: ReactNode }) {
  return (
    <div className={`mk mk-landing ${editorialFonts}`}>
      <script dangerouslySetInnerHTML={{ __html: JS_FLAG }} />
      <MotionProvider>{children}</MotionProvider>
    </div>
  );
}
