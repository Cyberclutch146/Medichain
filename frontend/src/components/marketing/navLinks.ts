/** Shared by the (client) navigation and the (server) footer — kept out of 'use client' modules. */
export const NAV_LINKS = [
  { id: 'how-it-works', label: 'How it works' },
  { id: 'tamper-test', label: 'Tamper test' },
  { id: 'for-doctors', label: 'For doctors' },
  { id: 'privacy', label: 'Privacy' },
] as const;
