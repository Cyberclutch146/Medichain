'use client';

import React, { useEffect, useRef, useState } from 'react';
import { AlertCircle, ShieldCheck, X } from 'lucide-react';

export interface ToastMessage {
  id: number;
  text: string;
  tone: 'success' | 'notice';
}

const VISIBLE_MS = 6000; // Design Plan 03 §5.1: at least 6 s, paused while hovered, focused or hidden

/**
 * Always-mounted polite live region, so every message is announced (Plan 05, Slice 2).
 * The card enters from its final state via @starting-style (Plan 06, M4).
 */
export function Toast({ message, onDismiss }: { message: ToastMessage | null; onDismiss: () => void }) {
  const [leaving, setLeaving] = useState(false);
  const timer = useRef<ReturnType<typeof setTimeout>>(undefined);
  const dismiss = useRef(onDismiss);
  dismiss.current = onDismiss;

  const stop = () => clearTimeout(timer.current);
  const leave = () => {
    stop();
    setLeaving(true);
    timer.current = setTimeout(() => dismiss.current(), 160); // let the quick exit play
  };
  const start = () => {
    stop();
    timer.current = setTimeout(leave, VISIBLE_MS);
  };

  useEffect(() => {
    setLeaving(false);
    if (!message) return;
    start();
    const onVisibility = () => (document.hidden ? stop() : start());
    document.addEventListener('visibilitychange', onVisibility);
    return () => {
      stop();
      document.removeEventListener('visibilitychange', onVisibility);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [message?.id]);

  const Icon = message?.tone === 'notice' ? AlertCircle : ShieldCheck;

  return (
    <div role="status" aria-live="polite" className="fixed inset-x-4 bottom-4 z-50 flex justify-end sm:inset-x-auto sm:right-6 sm:bottom-6">
      {message && (
        <div
          key={message.id}
          data-leaving={leaving ? '' : undefined}
          onMouseEnter={stop}
          onMouseLeave={start}
          onFocus={stop}
          onBlur={start}
          className="mc-toast flex max-w-sm items-start gap-2.5 rounded-xl border border-ink-800 bg-ink py-3 pl-4 pr-1.5 text-sm font-medium text-surface shadow-lg"
        >
          <Icon className={`w-4 h-4 mt-0.5 flex-shrink-0 ${message.tone === 'notice' ? 'text-amber-soft' : 'text-verdigris-bright'}`} aria-hidden="true" />
          <span className="flex-1 pt-px">{message.text}</span>
          <button
            type="button"
            onClick={leave}
            aria-label="Dismiss message"
            className="-my-2 w-11 h-11 flex-shrink-0 rounded-lg text-mist hover:text-surface transition duration-quick ease-standard active:scale-[0.97] flex items-center justify-center"
          >
            <X className="w-4 h-4" aria-hidden="true" />
          </button>
        </div>
      )}
    </div>
  );
}
