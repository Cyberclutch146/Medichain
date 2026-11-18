'use client';

import { AnimatePresence, m } from 'motion/react';

const EASE = [0.16, 1, 0.3, 1] as const;

/**
 * Motion-driven seal for interactive surfaces. `match` draws a closed ring with a check;
 * `mismatch` breaks the ring and crosses it. Transitions re-draw rather than flash.
 */
export function SealState({ state, size = 44 }: { state: 'match' | 'mismatch'; size?: number }) {
  return (
    <svg aria-hidden="true" width={size} height={size} viewBox="0 0 40 40" fill="none" className="flex-none">
      <AnimatePresence mode="wait" initial={false}>
        {state === 'match' ? (
          <m.g key="match" exit={{ opacity: 0, transition: { duration: 0.15 } }}>
            <m.circle
              cx="20"
              cy="20"
              r="17"
              fill="currentColor"
              initial={{ opacity: 0, scale: 0.4 }}
              animate={{ opacity: 0.14, scale: 1 }}
              transition={{ duration: 0.6, ease: EASE, delay: 0.15 }}
              style={{ transformOrigin: '20px 20px' }}
            />
            <m.circle
              cx="20"
              cy="20"
              r="17"
              stroke="currentColor"
              strokeWidth="1.75"
              transform="rotate(-90 20 20)"
              initial={{ pathLength: 0 }}
              animate={{ pathLength: 1 }}
              transition={{ duration: 0.7, ease: EASE }}
            />
            <m.path
              d="M13 20.5l4.6 4.6L27.2 15"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
              initial={{ pathLength: 0 }}
              animate={{ pathLength: 1 }}
              transition={{ duration: 0.45, ease: EASE, delay: 0.45 }}
            />
          </m.g>
        ) : (
          <m.g key="mismatch" exit={{ opacity: 0, transition: { duration: 0.15 } }}>
            <m.circle
              cx="20"
              cy="20"
              r="17"
              stroke="currentColor"
              strokeWidth="1.75"
              strokeDasharray="5 4"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              transition={{ duration: 0.35 }}
            />
            <m.path
              d="M14.5 14.5l11 11M25.5 14.5l-11 11"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              initial={{ pathLength: 0 }}
              animate={{ pathLength: 1 }}
              transition={{ duration: 0.4, ease: EASE, delay: 0.1 }}
            />
          </m.g>
        )}
      </AnimatePresence>
    </svg>
  );
}
