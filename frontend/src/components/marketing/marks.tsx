import type { CSSProperties } from 'react';

/** Thin editorial arrow — lighter than icon-set arrows, matches the serif's stroke contrast. */
export function Arrow({ className = '', size = 18 }: { className?: string; size?: number }) {
  return (
    <svg
      aria-hidden="true"
      className={`mk-arrow ${className}`}
      width={size}
      height={size}
      viewBox="0 0 20 20"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.5"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <path d="M3.5 10h12.5M11.5 5.5 16 10l-4.5 4.5" />
    </svg>
  );
}

/** Brand mark: the seal — a ring closed by a check. */
export function Wordmark({ className = '' }: { className?: string }) {
  return (
    <span className={`inline-flex items-center gap-2.5 ${className}`}>
      <svg aria-hidden="true" width="22" height="22" viewBox="0 0 24 24" fill="none" className="flex-none">
        <circle cx="12" cy="12" r="10.25" stroke="currentColor" strokeWidth="1.5" opacity="0.9" />
        <path d="M7.6 12.3l3 3 5.8-6.3" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
      <span className="mk-wordmark mk-display text-[1.3125rem] font-[500] tracking-[-0.02em] leading-none">MediChain</span>
    </span>
  );
}

/**
 * CSS-animated seal (no JavaScript needed). Used where the moment must play even before
 * hydration — the hero specimen label. `delay` staggers the ring → ink → check sequence.
 */
export function SealMark({
  size = 30,
  delay = 0,
  className = '',
  animate = true,
}: {
  size?: number;
  delay?: number;
  className?: string;
  animate?: boolean;
}) {
  const style = { '--seal-delay': `${delay}ms` } as CSSProperties;
  return (
    <svg
      aria-hidden="true"
      width={size}
      height={size}
      viewBox="0 0 40 40"
      fill="none"
      className={className}
      style={style}
    >
      {/* fill-opacity (not opacity): the ink keyframes animate `opacity`, which must not override the tint. */}
      <circle cx="20" cy="20" r="17" fill="currentColor" fillOpacity={0.12} className={animate ? 'mk-seal-ink' : undefined} />
      <circle
        cx="20"
        cy="20"
        r="17"
        stroke="currentColor"
        strokeWidth="1.75"
        pathLength={1}
        transform="rotate(-90 20 20)"
        className={animate ? 'mk-seal-ring' : undefined}
      />
      <path
        d="M13 20.5l4.6 4.6L27.2 15"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
        pathLength={1}
        className={animate ? 'mk-seal-check' : undefined}
      />
    </svg>
  );
}
