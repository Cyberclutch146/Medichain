'use client';

import React, { useEffect, useState } from 'react';
import { Check, Copy } from 'lucide-react';

/** Copies `value`; the icon crossfades to a check for 1.5 s (Design Plan 06, M9). */
export function CopyButton({ value, label }: { value: string; label: string }) {
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    if (!copied) return;
    const t = setTimeout(() => setCopied(false), 1500);
    return () => clearTimeout(t);
  }, [copied]);

  return (
    <span className="flex-shrink-0">
      <button
        type="button"
        onClick={() =>
          navigator.clipboard
            ?.writeText(value)
            .then(() => setCopied(true))
            .catch(() => {})
        }
        aria-label={`Copy ${label}`}
        className="-mt-3 flex h-11 w-11 items-center justify-center rounded-[3px] text-mist transition duration-quick ease-standard hover:bg-paper/10 hover:text-paper active:scale-[0.97]"
      >
        {copied ? (
          <Check key="done" className="mc-swap h-4 w-4 text-verdigris-bright" aria-hidden="true" />
        ) : (
          <Copy key="copy" className="mc-swap w-4 h-4" aria-hidden="true" />
        )}
      </button>
      <span className="sr-only" role="status">
        {copied ? `${label} copied` : ''}
      </span>
    </span>
  );
}
