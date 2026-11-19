import type { ReactNode } from 'react';
import { editorialFonts } from '../fonts';
// One visual system for both surfaces (Plan 05, D-A): the app reuses the landing page's type,
// buttons, links, grain and entrance classes. No Motion JS is loaded here.
import '../(marketing)/marketing.css';

export default function DashboardLayout({ children }: { children: ReactNode }) {
  return <div className={`mk ${editorialFonts}`}>{children}</div>;
}
