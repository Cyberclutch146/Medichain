'use client';

import { useRef } from 'react';
import { m, useReducedMotion, useScroll, useTransform, type MotionValue } from 'motion/react';
import { Reveal } from './Reveal';
import { SealMark } from './marks';
import { useMediaQuery } from './useMediaQuery';

interface Slip {
  date: string;
  title: string;
  source: string;
  value: string;
  scatter: { x: string; y: number; rotate: number };
}

/** Asha's records, oldest first. Scatter positions are hand-placed like paper dropped on a table. */
const SLIPS: Slip[] = [
  { date: '22 Oct 25', title: 'Lipid profile', source: 'Dr. Lal PathLabs', value: 'LDL 132', scatter: { x: '14%', y: 210, rotate: -8 } },
  { date: '22 Oct 25', title: 'HbA1c', source: 'Dr. Lal PathLabs', value: '8.6 %', scatter: { x: '4%', y: 22, rotate: 6 } },
  { date: '12 Jan 26', title: 'Prescription', source: 'Dr. Mehta, clinic', value: 'Metformin', scatter: { x: '22%', y: 330, rotate: 11 } },
  { date: '18 Mar 26', title: 'HbA1c', source: 'Apollo Diagnostics', value: '8.0 %', scatter: { x: '-2%', y: 300, rotate: -13 } },
  { date: '4 Sep 26', title: 'Glycemic panel', source: 'City Diagnostics', value: '7.4 %', scatter: { x: '18%', y: 98, rotate: -4 } },
];

const ROW = 88; // ordered spacing in px

export function FolderToRecord() {
  const isDesktop = useMediaQuery('(min-width: 1024px)');
  return (
    <section aria-labelledby="folder-title" className="mk-paper-grain relative bg-paper text-ink">
      {/* Key by breakpoint so scroll offsets are re-measured for the new layout. */}
      <FolderToRecordInner key={isDesktop ? 'desktop' : 'mobile'} isDesktop={isDesktop} />
    </section>
  );
}

function FolderToRecordInner({ isDesktop }: { isDesktop: boolean }) {
  const track = useRef<HTMLDivElement>(null);
  const reduce = useReducedMotion();
  const { scrollYProgress } = useScroll({
    target: track,
    // Desktop: finish while the stage is still pinned (pin releases near 0.8 of the viewport).
    offset: isDesktop ? ['start 0.18', 'end 0.8'] : ['start 0.85', 'end 0.55'],
  });
  const progress = useTransform(scrollYProgress, (p) => (reduce ? 1 : p));

  const ruleScale = useTransform(progress, [0.62, 0.86], [0, 1]);
  const captionOpacity = useTransform(progress, [0.8, 0.94], [0, 1]);

  return (
    <div className="mk-container mk-section">
      <div ref={track} className="grid grid-cols-12 gap-x-6 gap-y-14 lg:h-[190vh]">
        <div className="col-span-12 lg:sticky lg:top-[18vh] lg:col-span-5 lg:h-fit lg:self-start">
          <Reveal as="h2" className="mk-h2" id="folder-title">
            Six years of reports. Three labs. One plastic folder.
          </Reveal>
          <div className="mk-body mt-8 max-w-[29rem] space-y-5 text-ink-950/80">
            <p>
              Asha manages type 2 diabetes. Her results live in a folder, a phone gallery and a WhatsApp thread.
              Her doctor has eight minutes, and no way to tell whether a page was ever edited.
            </p>
            <p>
              MediChain reads each report, checks the numbers with her, seals it, and puts it in order. One
              history from any lab, which anyone she chooses can verify.
            </p>
          </div>
        </div>

        <div className="col-span-12 lg:sticky lg:top-[18vh] lg:col-span-6 lg:col-start-7 lg:h-fit lg:self-start">
          <div
            className="relative h-[34rem] sm:h-[33rem]"
            role="img"
            aria-label="Five scattered reports from three labs, dated October 2025 to September 2026, settling into one ordered, sealed timeline."
          >
            {/* Timeline rule the ordered slips hang from. */}
            <m.div
              aria-hidden="true"
              style={{ scaleY: ruleScale }}
              className="absolute left-[7px] top-[36px] h-[352px] w-px origin-top bg-verdigris"
            />
            {SLIPS.map((slip, i) => (
              <SlipCard key={slip.title + slip.date} slip={slip} index={i} progress={progress} />
            ))}
            <m.p
              style={{ opacity: captionOpacity }}
              className="mk-caption absolute left-8 top-[calc(5*88px+0.75rem)] font-normal text-muted"
            >
              Five reports. Three labs. One sealed history.
            </m.p>
          </div>
        </div>
      </div>
    </div>
  );
}

function SlipCard({ slip, index, progress }: { slip: Slip; index: number; progress: MotionValue<number> }) {
  const start = 0.04 + index * 0.025;
  const end = 0.52 + index * 0.045;
  const x = useTransform(progress, [start, end], [slip.scatter.x, '0%']);
  const y = useTransform(progress, [start, end], [slip.scatter.y, index * ROW]);
  const rotate = useTransform(progress, [start, end], [slip.scatter.rotate, 0]);
  // The lifted shadow fades via opacity on its own layer: box-shadow itself never animates (Plan 06 §2.2).
  const liftOpacity = useTransform(progress, [start, end], [1, 0]);
  const dotScale = useTransform(progress, [0.7 + index * 0.03, 0.78 + index * 0.03], [0, 1]);

  return (
    <>
      <m.div
        aria-hidden="true"
        style={{ y, scale: dotScale }}
        className="absolute left-0 top-[29px] grid h-[15px] w-[15px] place-items-center rounded-full bg-paper text-verdigris"
      >
        <SealMark size={15} animate={false} />
      </m.div>
      <m.div
        aria-hidden="true"
        style={{ x, y, rotate, zIndex: index === 4 ? 6 : index + 1 }}
        className="absolute left-8 top-0 w-[calc(100%-3rem)] max-w-[28rem] origin-center rounded-[3px] border border-rule-warm bg-white shadow-[0_1px_0_rgb(var(--color-ink-950-rgb)/0.06)]"
      >
        <m.span
          aria-hidden="true"
          style={{ opacity: liftOpacity }}
          className="pointer-events-none absolute inset-0 -z-10 rounded-[3px] shadow-[0_22px_40px_-22px_rgb(var(--color-ink-950-rgb)/0.45)]"
        />
        <div className="grid h-[72px] grid-cols-[1fr_auto] items-center gap-x-4 px-4 sm:grid-cols-[4.75rem_1fr_auto] sm:px-5">
          <span className="mk-num hidden font-code text-[0.8125rem] text-muted sm:block">{slip.date}</span>
          <span className="min-w-0">
            <span className="mk-display block truncate text-[1.0625rem] leading-snug">{slip.title}</span>
            <span className="mk-caption block truncate font-normal text-muted">
              <span className="mk-num sm:hidden">{slip.date}, </span>
              {slip.source}
            </span>
          </span>
          <span className="mk-display mk-num whitespace-nowrap text-[1.1875rem]">{slip.value}</span>
        </div>
      </m.div>
    </>
  );
}
