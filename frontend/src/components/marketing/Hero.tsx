'use client';

import Image from 'next/image';
import Link from 'next/link';
import { useEffect, useRef } from 'react';
import { m, useReducedMotion, useScroll, useTransform } from 'motion/react';
import { useMediaQuery } from './useMediaQuery';
import heroImage from '@/assets/marketing/hero-glassware.jpg';
import { SPECIMEN, groupHex } from '@/lib/specimen';
import { Arrow, SealMark } from './marks';

const HEADLINE: { text: string; italic?: string }[] = [
  { text: 'Medical records' },
  { text: 'that can ', italic: 'prove' },
  { text: 'themselves.' },
];

export function Hero({ fingerprint }: { fingerprint: string }) {
  const ref = useRef<HTMLElement>(null);
  const reduce = useReducedMotion();
  // On small screens the hero is taller than the viewport: the copy and label are still being
  // read while scrolling, so only the photograph moves there. Desktop also drifts/fades the copy.
  const isDesktop = useMediaQuery('(min-width: 1024px)');
  const moveContent = isDesktop && !reduce;
  const { scrollYProgress } = useScroll({ target: ref, offset: ['start start', 'end start'] });
  const imageY = useTransform(scrollYProgress, [0, 1], ['0%', reduce ? '0%' : '16%']);
  const contentY = useTransform(scrollYProgress, [0, 1], ['0%', moveContent ? '-10%' : '0%']);
  const contentOpacity = useTransform(scrollYProgress, [0, 0.75], [1, moveContent ? 0.15 : 1]);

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

      <m.div
        style={{ y: contentY, opacity: contentOpacity }}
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
            <a href="#tamper-test" className="mk-link text-paper">
              Try the tamper test
              <Arrow size={16} />
            </a>
          </div>

          <p className="mk-caption mk-fade-up mt-8 text-mist/90" style={{ '--d': '820ms' } as React.CSSProperties}>
            A working prototype, shown with synthetic patient data.
          </p>
        </div>

        <div className="col-span-12 flex justify-end lg:col-span-4 lg:self-end xl:col-span-5">
          <SpecimenLabel fingerprint={fingerprint} />
        </div>
      </m.div>
    </section>
  );
}

function SpecimenLabel({ fingerprint }: { fingerprint: string }) {
  const groups = groupHex(fingerprint);
  return (
    <figure
      aria-label={`Sample sealed report: HbA1c 7.4 percent from ${SPECIMEN.issuerShort}, unchanged since ${SPECIMEN.collectedDisplay}`}
      className="mk-specimen relative w-[min(100%,18rem)] sm:w-[19.5rem] rounded-[3px] bg-paper px-6 pb-5 pt-5 text-ink shadow-[0_44px_80px_-36px_rgba(0,0,0,0.85),0_18px_30px_-20px_rgba(0,0,0,0.5)] [--tilt-from:-6deg] [--tilt:-1.5deg] lg:[--tilt:-2.5deg]"
    >
      <div className="flex items-baseline justify-between gap-4">
        <span className="mk-caption font-semibold">{SPECIMEN.issuerShort}</span>
        <span className="mk-caption mk-num font-code font-normal text-muted">04 Sep 2026</span>
      </div>
      <p className="mk-caption mt-0.5 font-normal text-muted">{SPECIMEN.title}</p>

      <div className="mt-6 flex items-end justify-between gap-4">
        <div>
          <p className="mk-display text-[1.1875rem] leading-tight">HbA1c</p>
          <p className="mk-caption font-normal text-muted">Glycated haemoglobin</p>
        </div>
        <p className="mk-display mk-num text-[2.875rem] font-[380] leading-[0.9] tracking-[-0.03em]">
          7.4<span className="ml-1 text-[1.25rem] tracking-normal">%</span>
        </p>
      </div>

      <div aria-hidden="true" className="-mx-6 mt-6 border-t border-dashed border-ink-950/25" />

      <p className="mk-caption mt-4 font-normal text-muted">Fingerprint</p>
      <p className="mk-num mt-1 font-code text-[0.8125rem] tracking-[0.02em] text-ink-950/85">
        {groups[0]} {groups[1]} {groups[2]}…
      </p>

      <figcaption className="mt-4 flex items-center gap-3 text-verdigris-deep">
        <SealMark size={30} delay={1700} />
        <span className="mk-seal-label text-[0.875rem] font-medium" style={{ '--seal-delay': '1700ms' } as React.CSSProperties}>
          Unchanged since {SPECIMEN.collectedDisplay}
        </span>
      </figcaption>
    </figure>
  );
}
