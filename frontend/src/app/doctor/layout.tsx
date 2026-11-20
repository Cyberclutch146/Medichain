import type { ReactNode } from 'react';
import { editorialFonts } from '../fonts';
// The doctor's view uses the dashboard's type, buttons and grain. Written out here rather than
// re-exported from the dashboard layout: the re-export breaks `next build` (Invariant on /opengraph-image.jpg).
import '../(marketing)/marketing.css';

export default function DoctorLayout({ children }: { children: ReactNode }) {
  return <div className={`mk ${editorialFonts}`}>{children}</div>;
}
