'use client';

import Link from 'next/link';
import { useCallback, useEffect, useRef, useState } from 'react';
import { AnimatePresence, m, useMotionValueEvent, useScroll, useSpring } from 'motion/react';
import { Arrow, Wordmark } from './marks';
import { NAV_LINKS } from './navLinks';


const EASE = [0.16, 1, 0.3, 1] as const;

export function MarketingNav() {
  const { scrollY, scrollYProgress } = useScroll();
  const progress = useSpring(scrollYProgress, { stiffness: 220, damping: 40, restDelta: 0.001 });
  const [solid, setSolid] = useState(false);
  const [hidden, setHidden] = useState(false);
  const [active, setActive] = useState<string | null>(null);
  const [open, setOpen] = useState(false);
  const lastY = useRef(0);
  const menuButton = useRef<HTMLButtonElement>(null);
  const firstMenuLink = useRef<HTMLAnchorElement>(null);

  useMotionValueEvent(scrollY, 'change', (y) => {
    const hero = document.getElementById('top');
    const heroEnd = hero ? hero.offsetHeight - 76 : 600;
    setSolid(y > heroEnd);
    const delta = y - lastY.current;
    if (Math.abs(delta) > 8) {
      setHidden(delta > 0 && y > heroEnd * 0.5);
      lastY.current = y;
    }
  });

  // Scrollspy: the section crossing the middle band of the viewport is "current".
  useEffect(() => {
    const ids = ['top', ...NAV_LINKS.map((l) => l.id)];
    const io = new IntersectionObserver(
      (entries) => {
        for (const entry of entries) {
          if (entry.isIntersecting) setActive(entry.target.id === 'top' ? null : entry.target.id);
        }
      },
      { rootMargin: '-45% 0px -50% 0px' },
    );
    ids.forEach((id) => {
      const el = document.getElementById(id);
      if (el) io.observe(el);
    });
    return () => io.disconnect();
  }, []);

  const closeMenu = useCallback(() => {
    setOpen(false);
    menuButton.current?.focus();
  }, []);

  // Menu: lock scroll, focus first link, close on Escape.
  useEffect(() => {
    if (!open) return;
    const { overflow } = document.body.style;
    document.body.style.overflow = 'hidden';
    firstMenuLink.current?.focus();
    const onKey = (e: KeyboardEvent) => e.key === 'Escape' && closeMenu();
    window.addEventListener('keydown', onKey);
    return () => {
      document.body.style.overflow = overflow;
      window.removeEventListener('keydown', onKey);
    };
  }, [open, closeMenu]);

  const onDark = !solid;

  return (
    <>
      <m.header
        initial={false}
        animate={{ y: hidden && !open ? '-100%' : '0%' }}
        transition={{ duration: 0.5, ease: EASE }}
        onFocusCapture={() => setHidden(false)}
        className={`fixed inset-x-0 top-0 z-50 transition-[background-color,color,box-shadow] duration-500 ${
          onDark
            ? 'mk-on-dark bg-transparent text-paper'
            : 'bg-paper-base/[0.97] text-ink shadow-[0_1px_0_rgba(11,20,22,0.09)]'
        }`}
      >
        <div className="mk-container flex h-[76px] items-center justify-between gap-6">
          <Link href="/" aria-label="MediChain home" className="-m-1 p-1">
            <Wordmark className={onDark ? 'text-paper' : 'text-ink'} />
          </Link>

          <nav aria-label="Primary" className="hidden lg:block">
            <ul className="flex items-center gap-9 text-[0.9375rem]">
              {NAV_LINKS.map((link) => (
                <li key={link.id}>
                  <a
                    href={`#${link.id}`}
                    aria-current={active === link.id ? 'true' : undefined}
                    className={`mk-navlink transition-colors duration-300 ${
                      onDark ? 'text-paper-base/80 hover:text-paper' : 'text-ink-950/70 hover:text-ink'
                    } aria-[current=true]:text-current`}
                  >
                    {link.label}
                  </a>
                </li>
              ))}
            </ul>
          </nav>

          <div className="flex items-center gap-3">
            {/* Wrapper owns visibility: `.mk-btn` sets display and would beat a `hidden` utility. */}
            <span className="hidden sm:inline-flex">
              <Link
                href="/dashboard"
                className={`mk-btn !min-h-[2.75rem] !px-4 !text-[0.875rem] ${onDark ? 'mk-btn--ghost-dark' : 'mk-btn--dark'}`}
              >
                Open the vault
                <Arrow size={16} />
              </Link>
            </span>
            <button
              ref={menuButton}
              type="button"
              aria-expanded={open}
              aria-controls="mk-menu"
              onClick={() => setOpen(true)}
              className="mk-navlink min-h-[44px] px-1 text-[0.9375rem] font-medium lg:hidden"
            >
              Menu
            </button>
          </div>
        </div>

        {/* Reading progress — appears once the header becomes a surface. */}
        <m.div
          aria-hidden="true"
          style={{ scaleX: progress }}
          className={`absolute inset-x-0 bottom-0 h-px origin-left bg-verdigris transition-opacity duration-500 ${
            solid ? 'opacity-100' : 'opacity-0'
          }`}
        />
      </m.header>

      <AnimatePresence>
        {open && (
          <m.div
            id="mk-menu"
            role="dialog"
            aria-modal="true"
            aria-label="Site menu"
            className="mk-on-dark fixed inset-0 z-[60] flex flex-col bg-ink-950 text-paper lg:hidden"
            initial={{ clipPath: 'inset(0 0 100% 0)' }}
            animate={{ clipPath: 'inset(0 0 0% 0)' }}
            exit={{ clipPath: 'inset(0 0 100% 0)', transition: { duration: 0.4, ease: [0.4, 0, 1, 1] } }}
            transition={{ duration: 0.6, ease: EASE }}
          >
            <div className="mk-container flex h-[76px] items-center justify-between">
              <Wordmark />
              <button type="button" onClick={closeMenu} className="mk-navlink min-h-[44px] px-1 text-[0.9375rem] font-medium">
                Close
              </button>
            </div>
            <nav aria-label="Mobile" className="mk-container flex flex-1 flex-col justify-center pb-16">
              <ul className="space-y-2">
                {NAV_LINKS.map((link, i) => (
                  <m.li
                    key={link.id}
                    initial={{ opacity: 0, y: 24 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.6, ease: EASE, delay: 0.18 + i * 0.06 }}
                  >
                    <a
                      ref={i === 0 ? firstMenuLink : undefined}
                      href={`#${link.id}`}
                      onClick={() => setOpen(false)}
                      className="mk-h2 block py-2 !text-[clamp(2.25rem,9vw,3.25rem)]"
                    >
                      {link.label}
                    </a>
                  </m.li>
                ))}
              </ul>
              <m.div
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                transition={{ duration: 0.6, delay: 0.5 }}
                className="mt-12"
              >
                <Link href="/dashboard" className="mk-btn mk-btn--light">
                  Open the patient vault
                  <Arrow />
                </Link>
              </m.div>
            </nav>
          </m.div>
        )}
      </AnimatePresence>
    </>
  );
}
