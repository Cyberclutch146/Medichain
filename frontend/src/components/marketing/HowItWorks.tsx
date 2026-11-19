'use client';

import { useEffect, useRef, useState, type ReactNode } from 'react';
import { AnimatePresence, m } from 'motion/react';
import { Reveal } from './Reveal';
import { AddVisual, SealVisual, ShareVisual } from './StepVisuals';

import { EASE } from '@/lib/motion';

interface Step {
  title: string;
  body: string;
  details: string[];
  visualLabel: string;
}

const STEPS: Step[] = [
  {
    title: 'Add a report',
    body: 'Upload a PDF or a photo of the page. It is encrypted before it is stored. MediChain reads the values and asks you about anything it is unsure of. Nothing is saved until you confirm.',
    details: ['Per-file AES-256-GCM encryption', 'A human check before anything is saved'],
    visualLabel:
      'A glycemic and renal panel with four values read from it. Three are marked read clearly; serum creatinine is marked please check, because it was read two ways.',
  },
  {
    title: 'It is sealed',
    body: 'A fingerprint of the file is written to a public ledger. Later, anyone can check the file against it without seeing a single result. Change one digit and the fingerprint stops matching.',
    details: ['Salted SHA-256 fingerprint', 'Public ledger: Polygon Amoy testnet'],
    visualLabel: 'The report’s fingerprint, written to block 14,892,104 of a public ledger. Only the fingerprint leaves the vault.',
  },
  {
    title: 'Share on your terms',
    body: 'Give a doctor the reports they need, for as long as they need them. Every view is logged in plain language. Stop sharing in one tap, and access ends at once.',
    details: ['Access that expires by itself', 'A tamper-evident log of every view'],
    visualLabel:
      'Dr. Arvind Rao can see three reports for six more days. The log shows he opened two reports and checked a seal this morning. A stop sharing control is shown.',
  },
];

export function HowItWorks({ fingerprint }: { fingerprint: string }) {
  const [active, setActive] = useState(0);
  const stepRefs = useRef<(HTMLElement | null)[]>([]);

  useEffect(() => {
    const io = new IntersectionObserver(
      (entries) => {
        for (const entry of entries) {
          if (entry.isIntersecting) setActive(Number((entry.target as HTMLElement).dataset.step));
        }
      },
      { rootMargin: '-48% 0px -48% 0px' },
    );
    stepRefs.current.forEach((el) => el && io.observe(el));
    return () => io.disconnect();
  }, []);

  const visuals: ReactNode[] = [<AddVisual key="add" />, <SealVisual key="seal" fingerprint={fingerprint} />, <ShareVisual key="share" />];

  return (
    <section id="how-it-works" aria-labelledby="how-title" className="mk-paper-grain relative bg-paper-2 text-ink">
      <div className="mk-container mk-section">
        <div className="grid grid-cols-12 gap-x-6 gap-y-6 lg:items-end">
          <Reveal as="h2" id="how-title" className="mk-h2 col-span-12 lg:col-span-7">
            From upload to proof, in three steps.
          </Reveal>
          <div className="mk-body col-span-12 max-w-[30rem] text-ink-950/75 lg:col-span-4 lg:col-start-9">
            <p>The technology stays out of sight. What you see is a report you can trust, and a record of who looked at it.</p>
          </div>
        </div>

        <div className="mt-16 grid grid-cols-12 gap-x-6 lg:mt-24">
          {/* Pinned visual (desktop) */}
          <div className="hidden lg:sticky lg:top-[16vh] lg:col-span-6 lg:block lg:h-fit lg:self-start">
            <div className="relative min-h-[30rem] rounded-[3px] border border-rule-warm bg-white p-9 shadow-[0_30px_60px_-40px_rgb(var(--color-ink-950-rgb)/0.35)]">
              <StepRail active={active} />
              {/* Both states share one grid cell and crossfade together; blur hides the overlap (Plan 06 §2.2). */}
              <div className="mt-8 grid">
                <AnimatePresence initial={false}>
                  <m.div
                    key={active}
                    role="img"
                    aria-label={STEPS[active].visualLabel}
                    initial={{ opacity: 0, filter: 'blur(2px)' }}
                    animate={{ opacity: 1, filter: 'blur(0px)' }}
                    exit={{ opacity: 0, filter: 'blur(2px)', transition: { duration: 0.17, ease: EASE } }}
                    transition={{ duration: 0.24, ease: EASE }}
                    className="[grid-area:1/1]"
                  >
                    {visuals[active]}
                  </m.div>
                </AnimatePresence>
              </div>
            </div>
          </div>

          {/* Steps */}
          <ol className="col-span-12 lg:col-span-5 lg:col-start-8">
            {STEPS.map((step, i) => (
              <li
                key={step.title}
                ref={(el) => {
                  stepRefs.current[i] = el;
                }}
                data-step={i}
                className="border-t border-ink-950/15 py-12 first:border-t-0 first:pt-0 lg:min-h-[60vh] lg:border-t-0 lg:pb-[14vh] lg:pt-2 lg:first:pt-2"
              >
                <div>
                  <p
                    aria-hidden="true"
                    className={`mk-display mk-num text-[clamp(3.5rem,6vw,5.5rem)] font-[300] leading-none tracking-[-0.04em] transition-colors duration-500 ${
                      active === i ? 'text-verdigris-deep' : 'text-ink-950/50'
                    }`}
                  >
                    0{i + 1}
                  </p>
                  <h3 className="mk-h3 mt-5">{step.title}</h3>
                  <p className="mk-body mt-4 max-w-[30rem] text-ink-950/75">{step.body}</p>
                  <ul className="mt-6 space-y-1.5">
                    {step.details.map((d) => (
                      <li key={d} className="mk-caption flex items-center gap-2.5 font-normal text-ink-950/70">
                        <span aria-hidden="true" className="h-px w-4 bg-ink-950/35" />
                        {d}
                      </li>
                    ))}
                  </ul>
                </div>

                {/* Inline visual (mobile & tablet) */}
                <div role="img" aria-label={step.visualLabel} className="mt-10 rounded-[3px] border border-rule-warm bg-white p-6 sm:p-8 lg:hidden">
                  {i === 0 ? <AddVisual /> : i === 1 ? <SealVisual fingerprint={fingerprint} /> : <ShareVisual />}
                </div>
              </li>
            ))}
          </ol>
        </div>
      </div>
    </section>
  );
}

function StepRail({ active }: { active: number }) {
  return (
    <div aria-hidden="true" className="flex items-center gap-3">
      {STEPS.map((s, i) => (
        <div key={s.title} className="flex flex-1 flex-col gap-2">
          <div className="h-[2px] w-full overflow-hidden bg-rule-warm">
            <m.div
              className="h-full origin-left bg-ink"
              initial={false}
              animate={{ scaleX: i <= active ? 1 : 0 }}
              transition={{ duration: 0.6, ease: EASE }}
            />
          </div>
          <span className={`mk-caption transition-colors duration-500 ${i === active ? 'text-ink' : 'font-normal text-muted'}`}>
            {s.title}
          </span>
        </div>
      ))}
    </div>
  );
}
