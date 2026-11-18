'use client';

import { useEffect, useRef, type CSSProperties, type ReactNode } from 'react';

type RevealTag = 'div' | 'section' | 'p' | 'li' | 'ul' | 'ol' | 'h2' | 'h3' | 'figure' | 'span' | 'article' | 'header' | 'dl';

interface RevealProps {
  as?: RevealTag;
  /** Stagger offset in milliseconds. */
  delay?: number;
  /** Rise distance in pixels (default 28). */
  y?: number;
  className?: string;
  id?: string;
  children: ReactNode;
}

/**
 * Scroll-triggered entrance. Content is visible without JavaScript; the stylesheet only hides
 * targets once the page is marked `.js`, and a CSS failsafe reveals anything never armed.
 * Sets `data-in` (not a class) so React re-renders never strip the state.
 */
export function Reveal({ as = 'div', delay = 0, y, className, id, children }: RevealProps) {
  const ref = useRef<HTMLElement | null>(null);

  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    el.setAttribute('data-armed', '');
    if (typeof IntersectionObserver === 'undefined') {
      el.setAttribute('data-in', '');
      return;
    }
    const io = new IntersectionObserver(
      ([entry]) => {
        if (entry.isIntersecting) {
          el.setAttribute('data-in', '');
          io.disconnect();
        }
      },
      { rootMargin: '0px 0px -10% 0px', threshold: 0.08 },
    );
    io.observe(el);
    return () => io.disconnect();
  }, []);

  const style = {
    '--reveal-delay': `${delay}ms`,
    ...(y !== undefined ? { '--reveal-y': `${y}px` } : {}),
  } as CSSProperties;

  const Tag = as as 'div';
  return (
    <Tag ref={ref as React.Ref<HTMLDivElement>} id={id} data-reveal="" className={className} style={style}>
      {children}
    </Tag>
  );
}
