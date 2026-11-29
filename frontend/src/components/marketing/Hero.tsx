'use client';

import Image from 'next/image';
import Link from 'next/link';
import { useEffect, useRef } from 'react';
import { m, useReducedMotion, useScroll, useTransform } from 'motion/react';
import heroImage from '@/assets/marketing/hero-glassware.jpg';
import { Arrow } from './marks';

const HEADLINE: { text: string; italic?: string }[] = [
  { text: 'Medical records' },
  { text: 'that can ', italic: 'prove' },
  { text: 'themselves.' },
];

export function Hero() {
  const ref = useRef<HTMLElement>(null);
  const reduce = useReducedMotion();
  // Only the photograph moves on scroll; the copy stays still while it is being read
  // (Design Plan 03 §6: parallax never on text or controls).
  const { scrollYProgress } = useScroll({ target: ref, offset: ['start start', 'end start'] });
  const imageY = useTransform(scrollYProgress, [0, 1], ['0%', reduce ? '0%' : '16%']);

  // Pause the ambient light loop when the hero is off-screen.
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const io = new IntersectionObserver(([entry]) => {
      if (entry.isIntersecting) el.removeAttribute('data-offscreen');
      else el.setAttribute('data-offscreen', '');
    });
    io.observe(el);
    return () => io.disconnect();
  }, []);

  return (
    <section
      id="top"
      ref={ref}
      aria-labelledby="hero-title"
      className="mk-on-dark relative isolate flex min-h-[100svh] overflow-hidden bg-ink-950 text-paper"
    >
      {/* Photograph — parallax on the wrapper, settle on the inner layer so they never fight. */}
      <m.div aria-hidden="true" style={{ y: imageY }} className="mk-hero-photo will-change-transform">
        <div className="mk-settle absolute inset-0">
          <Image
            src={heroImage}
            alt=""
            fill
            priority
            placeholder="blur"
            quality={72}
            // object-fit: cover renders wider than the box — size for the rendered width, not the box.
            sizes="(min-width: 1024px) 85vw, 220vw"
            className="object-cover object-[24%_58%] sm:object-[30%_58%] lg:object-[34%_56%]"
          />
        </div>
      </m.div>

      <div aria-hidden="true" className="mk-ambient [--light-x:34%] [--light-y:76%] lg:[--light-x:58%] lg:[--light-y:52%]" />

      {/* Legibility: vertical wash on small screens, a left-weighted wash on large screens. */}
      <div
        aria-hidden="true"
        className="absolute inset-0 [background:linear-gradient(180deg,rgba(11,20,22,0)_55%,rgba(11,20,22,0.4)_100%)] lg:[background:linear-gradient(90deg,rgba(11,20,22,0.55)_0%,rgba(11,20,22,0)_52%)]"
      />
      <div aria-hidden="true" className="mk-grain absolute inset-0" />
      <div aria-hidden="true" className="mk-curtain absolute inset-0 bg-ink-950" />

      <div
        className="mk-container relative grid w-full grid-cols-12 content-end gap-x-6 gap-y-14 pb-[clamp(3rem,9vh,6.5rem)] pt-[clamp(8.5rem,20vh,12rem)] lg:content-center lg:pt-[clamp(8rem,16vh,10rem)]"
      >
        <div className="col-span-12 lg:col-span-8 xl:col-span-7">
          <h1 id="hero-title" className="mk-h1 text-paper">
            {HEADLINE.map((line, i) => (
              <span key={line.text} className="mk-line" style={{ '--i': i } as React.CSSProperties}>
                <span>
                  {line.text}
                  {line.italic && <em className="font-[340] italic tracking-[-0.025em]">{line.italic}</em>}
                </span>
              </span>
            ))}
          </h1>

          <p
            className="mk-lede mk-fade-up mt-8 max-w-[29rem] text-mist sm:mt-10"
            style={{ '--d': '560ms' } as React.CSSProperties}
          >
            MediChain seals every lab report the moment you add it, shows you everyone who opens it, and
            hands your doctor the whole trend on a single page.
          </p>

          <div
            className="mk-fade-up mt-10 flex flex-col items-start gap-5 sm:flex-row sm:items-center sm:gap-8"
            style={{ '--d': '700ms' } as React.CSSProperties}
          >
            <Link href="/dashboard" className="mk-btn mk-btn--light">
              Open the patient vault
              <Arrow />
            </Link>
          </div>

          <p className="mk-caption mk-fade-up mt-8 text-mist/90" style={{ '--d': '820ms' } as React.CSSProperties}>
            A working prototype, shown with synthetic patient data.
          </p>
        </div>
      </div>
    </section>
  );
}
