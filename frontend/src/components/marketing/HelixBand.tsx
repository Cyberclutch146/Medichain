'use client';

import { useEffect, useRef } from 'react';
import { mountHelix } from '@/lib/helix';

/** Decorative double helix: the public-ledger strand paired with the vault strand. */
export function HelixBand({ className = '' }: { className?: string }) {
  const ref = useRef<HTMLCanvasElement>(null);
  useEffect(() => (ref.current ? mountHelix(ref.current) : undefined), []);
  return <canvas ref={ref} aria-hidden="true" className={`block h-full w-full ${className}`} />;
}
