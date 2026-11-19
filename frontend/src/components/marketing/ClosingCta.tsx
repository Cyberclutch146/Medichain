'use client';

import Image from 'next/image';
import Link from 'next/link';
import { useRef } from 'react';
import { m, useReducedMotion, useScroll, useTransform } from 'motion/react';
import closingImage from '@/assets/marketing/closing-graduations.jpg';
import { Arrow } from './marks';
import { Reveal } from './Reveal';

export function ClosingCta() {
  const ref = useRef<HTMLElement>(null);
  const reduce = useReducedMotion();
  const { scrollYProgress } = useScroll({ target: ref, offset: ['start end', 'end start'] });
  const y = useTransform(scrollYProgress, [0, 1], reduce ? ['0%', '0%'] : ['-7%', '7%']);

  return (
    <section ref={ref} aria-labelledby="closing-title" className="mk-on-dark relative isolate overflow-hidden bg-ink-950 text-paper">
      {/* Photograph — a tight crop of the graduated bottle: measurement, precision.
          Small screens: a band above the copy. Large screens: a half-bleed panel on the right. */}
      <div className="relative h-[22rem] overflow-hidden sm:h-[26rem] lg:absolute lg:inset-y-0 lg:right-0 lg:h-auto lg:w-[50vw]">
        <m.div aria-hidden="true" style={{ y }} className="absolute inset-x-0 -top-[8%] h-[116%] will-change-transform">
          <Image
            src={closingImage}
            alt=""
            fill
            placeholder="blur"
            quality={70}
            // Rendered width after cover-cropping is ~80vw on desktop, ~160vw on phones.
            sizes="(min-width: 1024px) 80vw, 160vw"
            className="object-cover object-[45%_45%]"
          />
        </m.div>
        <div
          aria-hidden="true"
          className="absolute inset-0 [background:linear-gradient(0deg,rgb(var(--color-ink-950-rgb))_0%,rgb(var(--color-ink-950-rgb)/0)_50%)] lg:[background:linear-gradient(90deg,rgb(var(--color-ink-950-rgb))_0%,rgb(var(--color-ink-950-rgb)/0)_40%)]"
        />
        <div aria-hidden="true" className="mk-grain absolute inset-0" />
      </div>

      <div className="mk-container relative">
        <div className="grid grid-cols-12 items-center gap-x-6 lg:min-h-[min(86svh,50rem)]">
          <div className="col-span-12 pb-24 pt-4 lg:col-span-5 lg:py-28">
            <Reveal as="h2" id="closing-title" className="mk-h2">
              Your history, in order. And sealed.
            </Reveal>
            <div className="mk-lede mt-8 max-w-[30rem] text-mist">
              <p>Open the prototype vault with Asha’s synthetic records, or check a report yourself.</p>
            </div>
            <div className="mt-10 flex flex-col items-start gap-5 sm:flex-row sm:items-center sm:gap-8">
              <Link href="/dashboard" className="mk-btn mk-btn--light">
                Open the patient vault
                <Arrow />
              </Link>
              <a href="#tamper-test" className="mk-link text-paper">
                Run the tamper test
                <Arrow size={16} />
              </a>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
