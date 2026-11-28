'use client';

import React, { useLayoutEffect, useRef, useState, type ReactNode } from 'react';
import Image from 'next/image';
import Link from 'next/link';
import mastheadImage from '@/assets/marketing/closing-graduations.jpg';
import { Wordmark } from './marketing/marks';

export type DashboardTab = 'overview' | 'reports' | 'doctor' | 'family';

export interface HeaderTab<T extends string> {
  id: T;
  label: string;
  /** A count shown beside the label, e.g. the number of reports. */
  badge?: number;
}

interface HeaderProps<T extends string> {
  tabs: HeaderTab<T>[];
  currentTab: T;
  onSelectTab: (tab: T) => void;
  /** Who is signed in, shown at the top right. */
  userName: string;
  onSignOut?: () => void;
  /** Tab-specific headline content shown under the nav. */
  children: ReactNode;
}

/** Ink masthead: the landing page's photograph world, nav, and each tab's headline. */
export function Header<T extends string>({ tabs, currentTab, onSelectTab, userName, onSignOut, children }: HeaderProps<T>) {
  const navRef = useRef<HTMLDivElement>(null);
  const tabRefs = useRef<Partial<Record<T, HTMLButtonElement | null>>>({});
  const barRef = useRef<HTMLSpanElement>(null);
  const [ready, setReady] = useState(false);

  // One underline slides to the active tab (transform only; first placement not animated).
  useLayoutEffect(() => {
    const place = () => {
      const tab = tabRefs.current[currentTab];
      if (tab && barRef.current) {
        barRef.current.style.transform = `translateX(${tab.offsetLeft}px) scaleX(${tab.offsetWidth / 100})`;
      }
    };
    place();
    const raf = requestAnimationFrame(() => setReady(true));
    const ro = new ResizeObserver(place);
    if (navRef.current) ro.observe(navRef.current);
    return () => {
      cancelAnimationFrame(raf);
      ro.disconnect();
    };
  }, [currentTab]);

  return (
    <header className="mk-on-dark relative isolate overflow-hidden bg-ink-950 text-paper">
      {/* Duotone still life, feathered into the ink; it settles once on load. */}
      <div
        aria-hidden="true"
        className="absolute inset-0 opacity-40 lg:left-[38%] lg:opacity-100 lg:[-webkit-mask-image:linear-gradient(90deg,transparent,black_40%)] lg:[mask-image:linear-gradient(90deg,transparent,black_40%)]"
      >
        <div className="mk-settle absolute inset-0">
          <Image
            src={mastheadImage}
            alt=""
            fill
            priority
            placeholder="blur"
            quality={70}
            sizes="(min-width: 1024px) 62vw, 100vw"
            className="object-cover object-[45%_40%]"
          />
        </div>
      </div>
      <div aria-hidden="true" className="mk-grain absolute inset-0" />

      <div className="mk-container relative">
        <div className="flex h-[72px] items-center justify-between gap-6">
          <Link href="/" aria-label="MediChain home" className="-m-1 flex min-h-[44px] items-center p-1">
            <Wordmark />
          </Link>
          <div className="flex items-center gap-4">
            <span className="mk-caption text-mist">{userName}</span>
            {onSignOut && (
              <button
                type="button"
                onClick={onSignOut}
                className="mk-caption min-h-[44px] px-2 text-paper/80 underline decoration-paper/40 underline-offset-4 transition-colors hover:text-paper"
              >
                Sign out
              </button>
            )}
          </div>
        </div>

        <nav aria-label="Dashboard sections" className="relative border-b border-paper/15">
          <div ref={navRef} className="flex gap-0 sm:gap-8">
            {tabs.map((tab) => {
              const active = tab.id === currentTab;
              return (
                <button
                  key={tab.id}
                  ref={(el) => {
                    tabRefs.current[tab.id] = el;
                  }}
                  type="button"
                  aria-current={active ? 'page' : undefined}
                  onClick={() => onSelectTab(tab.id)}
                  className={`flex min-h-[48px] flex-1 items-center justify-center gap-2 text-[0.9375rem] transition-colors sm:flex-none sm:justify-start ${
                    active ? 'font-medium text-paper' : 'text-paper/65 hover:text-paper'
                  }`}
                >
                  {tab.label}
                  {tab.badge !== undefined && <span className="mk-num font-code text-[0.8125rem] text-mist">{tab.badge}</span>}
                </button>
              );
            })}
          </div>
          <span
            ref={barRef}
            aria-hidden="true"
            className={`absolute bottom-[-1px] left-0 h-0.5 w-[100px] origin-left bg-verdigris-bright ${
              ready ? 'transition-transform duration-standard ease-move motion-reduce:transition-none' : 'opacity-0'
            }`}
          />
        </nav>

        {children}
      </div>
    </header>
  );
}
