import { IBM_Plex_Mono, IBM_Plex_Sans, Source_Serif_4 } from 'next/font/google';

/*
 * The editorial stack shared by the landing page and the patient app (DESIGN.md v1.4):
 *   Source Serif 4 (optical sizes) carries headings and clinical numerals; IBM Plex Sans the
 *   interface; IBM Plex Mono only for real fingerprints and dates.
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

export const editorialFonts = `${display.variable} ${text.variable} ${code.variable}`;
