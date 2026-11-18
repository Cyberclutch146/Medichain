'use client';

import { m } from 'motion/react';
import { SPECIMEN, groupHex } from '@/lib/specimen';
import { SealState } from './SealState';

const EASE = [0.16, 1, 0.3, 1] as const;

const rise = (i: number) => ({
  initial: { opacity: 0, y: 10 },
  animate: { opacity: 1, y: 0 },
  transition: { duration: 0.55, ease: EASE, delay: 0.12 + i * 0.09 },
});

/** Step 1 — values read from the report; one value asks for a human check. */
export function AddVisual() {
  return (
    <div className="relative">
      <SheetHeader />
      <div className="relative mt-5 overflow-hidden">
        {/* One reading pass down the table — explains "we read the values". */}
        <m.div
          aria-hidden="true"
          className="absolute inset-x-0 top-0 z-10 h-px bg-verdigris"
          initial={{ y: 0, opacity: 0 }}
          animate={{ y: 236, opacity: [0, 1, 1, 0] }}
          transition={{ duration: 1.4, ease: 'easeInOut', times: [0, 0.1, 0.85, 1] }}
        />
        <ul className="divide-y divide-rule-warm border-y border-rule-warm">
          {SPECIMEN.values.map((v, i) => {
            const review = v.key === 'creatinine';
            return (
              <m.li key={v.key} {...rise(i)} className={`grid grid-cols-[1fr_auto] gap-x-4 gap-y-1 py-3.5 ${review ? 'bg-amber-base/[0.06] -mx-3 px-3' : ''}`}>
                <span className="text-[0.9375rem]">{v.label}</span>
                <span className="mk-display mk-num text-right text-[1.0625rem]">
                  {v.value} <span className="text-[0.8125rem] text-muted">{v.unit}</span>
                </span>
                {review ? (
                  <span className="mk-caption col-span-2 font-medium text-amber">
                    Please check. We read this two ways: 1.3 or 13?
                  </span>
                ) : (
                  <span className="mk-caption col-span-2 font-normal text-muted">Read clearly</span>
                )}
              </m.li>
            );
          })}
        </ul>
      </div>
      <m.p {...rise(5)} className="mk-caption mt-5 font-normal text-muted">
        Nothing is saved until Asha confirms.
      </m.p>
    </div>
  );
}

/** Step 2 — the file's fingerprint goes to a public ledger; nothing else does. */
export function SealVisual({ fingerprint }: { fingerprint: string }) {
  const groups = groupHex(fingerprint);
  return (
    <div>
      <SheetHeader compact />
      <m.div {...rise(1)} className="mt-6">
        <p className="mk-caption font-normal text-muted">Fingerprint of this file</p>
        <p className="mk-num mt-2 grid grid-cols-4 gap-x-3 gap-y-1 font-code text-[0.8125rem] text-ink-950/85">
          {groups.map((g) => (
            <span key={g}>{g}</span>
          ))}
        </p>
      </m.div>
      <m.div
        aria-hidden="true"
        initial={{ scaleY: 0 }}
        animate={{ scaleY: 1 }}
        transition={{ duration: 0.5, ease: EASE, delay: 0.45 }}
        className="ml-[22px] mt-4 h-10 w-px origin-top bg-ink-950/25"
      />
      <m.div {...rise(5)} className="flex items-center gap-4 rounded-[3px] border border-rule-warm bg-paper px-4 py-4">
        <span className="text-verdigris-deep">
          <SealState state="match" size={44} />
        </span>
        <span>
          <span className="block text-[0.9375rem] font-medium">Written to the public ledger</span>
          <span className="mk-caption mk-num block font-normal text-muted">
            Block {SPECIMEN.sealedBlock.toLocaleString('en-IN')}, {SPECIMEN.sealedAt}
          </span>
        </span>
      </m.div>
      <m.p {...rise(6)} className="mk-caption mt-5 font-normal text-muted">
        Only the fingerprint leaves the vault. No names, no results.
      </m.p>
    </div>
  );
}

/** Step 3 — time-boxed access with a plain-language log and a one-tap stop. */
export function ShareVisual() {
  const log = [
    { what: 'Opened the glycemic & renal panel', when: 'Today, 9:12' },
    { what: 'Checked the seal: unchanged', when: 'Today, 9:13' },
    { what: 'Opened the March HbA1c report', when: 'Today, 9:15' },
  ];
  return (
    <div>
      <m.div {...rise(0)} className="flex items-start justify-between gap-4">
        <div className="flex items-center gap-3.5">
          <span aria-hidden="true" className="mk-display grid h-11 w-11 flex-none place-items-center rounded-full bg-sage text-[1rem] text-verdigris-deep">
            AR
          </span>
          <span>
            <span className="block text-[1rem] font-medium">Dr. Arvind Rao</span>
            <span className="mk-caption block font-normal text-muted">Endocrinologist, Fortis</span>
          </span>
        </div>
        <span className="mk-caption mk-num whitespace-nowrap pt-1 font-medium text-verdigris-deep">6 days left</span>
      </m.div>

      <m.div {...rise(1)} className="mt-5">
        <div className="h-[3px] w-full overflow-hidden rounded-full bg-rule-warm">
          <m.div
            className="h-full origin-left bg-verdigris"
            initial={{ scaleX: 1 }}
            animate={{ scaleX: 6 / 7 }}
            transition={{ duration: 1.2, ease: EASE, delay: 0.5 }}
          />
        </div>
        <p className="mk-caption mt-2 font-normal text-muted">Can see 3 reports. Access ends on its own.</p>
      </m.div>

      <ol className="mt-7 border-t border-rule-warm">
        {log.map((entry, i) => (
          <m.li key={entry.what} {...rise(i + 2)} className="flex items-baseline justify-between gap-4 border-b border-rule-warm py-3">
            <span className="text-[0.9375rem]">{entry.what}</span>
            <span className="mk-caption mk-num whitespace-nowrap font-normal text-muted">{entry.when}</span>
          </m.li>
        ))}
      </ol>

      <m.div {...rise(6)} className="mt-6 flex items-center justify-between gap-4">
        <span className="mk-caption font-normal text-muted">Every view is logged for Asha.</span>
        <span className="inline-flex min-h-[2.5rem] items-center rounded-[3px] px-4 text-[0.875rem] font-medium text-vermilion-deep shadow-[inset_0_0_0_1px_rgba(185,28,28,0.45)]">
          Stop sharing
        </span>
      </m.div>
    </div>
  );
}

function SheetHeader({ compact = false }: { compact?: boolean }) {
  return (
    <m.div {...rise(0)} className="flex items-baseline justify-between gap-4 border-b border-ink-950/80 pb-3">
      <span>
        <span className={`mk-display block leading-tight ${compact ? 'text-[1.125rem]' : 'text-[1.3125rem]'}`}>
          {SPECIMEN.title}
        </span>
        <span className="mk-caption block font-normal text-muted">{SPECIMEN.issuer}</span>
      </span>
      <span className="mk-caption mk-num whitespace-nowrap font-code font-normal text-muted">04 Sep 2026</span>
    </m.div>
  );
}
