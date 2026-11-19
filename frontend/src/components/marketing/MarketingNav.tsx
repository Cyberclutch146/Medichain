'use client';

import Link from 'next/link';
import { useCallback, useEffect, useRef, useState } from 'react';
import { AnimatePresence, m, useMotionValueEvent, useScroll, useSpring } from 'motion/react';
import { Arrow, Wordmark } from './marks';
import { NAV_LINKS } from './navLinks';
import { EASE } from '@/lib/motion';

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

  const restoreFocus = useRef(false);
  const closeMenu = useCallback(() => {
    restoreFocus.current = true; // focus returns once the header is no longer inert (effect cleanup)
    setOpen(false);
  }, []);

  // Menu: lock scroll, focus first link, close on Escape, and make everything behind it inert
  // so Tab cannot leave the open menu.
  useEffect(() => {
    if (!open) return;
    const { overflow } = document.body.style;
    document.body.style.overflow = 'hidden';
    const behind = Array.from(document.querySelectorAll<HTMLElement>('.mk-skip, #mk-header, #main, .mk footer'));
    behind.forEach((el) => (el.inert = true));
    firstMenuLink.current?.focus();
    const onKey = (e: KeyboardEvent) => e.key === 'Escape' && closeMenu();
    window.addEventListener('keydown', onKey);
    return () => {
      document.body.style.overflow = overflow;
      behind.forEach((el) => (el.inert = false));
      if (restoreFocus.current) menuButton.current?.focus();
      restoreFocus.current = false;
      window.removeEventListener('keydown', onKey);
    };
  }, [open, closeMenu]);

  const onDark = !solid;

  return (
    <>
      {/* Hide/show is a CSS transform transition: it runs on the compositor while the page scrolls. */}
      <header
        id="mk-header"
        onFocusCapture={() => setHidden(false)}
        className={`fixed inset-x-0 top-0 z-50 transition-[transform,background-color,color,box-shadow] duration-[280ms] ease-enter motion-reduce:transition-[background-color,color] ${
          hidden && !open ? '-translate-y-full' : 'translate-y-0'
        } ${onDark ? 'mk-on-dark bg-transparent text-paper' : 'bg-paper/[0.97] text-ink shadow-[0_1px_0_rgb(var(--color-ink-950-rgb)/0.09)]'}`}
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
                      onDark ? 'text-paper/80 hover:text-paper' : 'text-ink-950/70 hover:text-ink'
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
      </header>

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
            exit={{ clipPath: 'inset(0 0 100% 0)', transition: { duration: 0.24, ease: EASE } }}
            transition={{ duration: 0.36, ease: EASE }}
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
                    initial={{ opacity: 0, y: 16 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.4, ease: EASE, delay: 0.08 + i * 0.05 }}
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
                transition={{ duration: 0.4, delay: 0.28 }}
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
