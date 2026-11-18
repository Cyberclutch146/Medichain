'use client';

import { useEffect, useId, useMemo, useRef, useState } from 'react';
import { AnimatePresence, m } from 'motion/react';
import { ORIGINAL_VALUES, SPECIMEN, canonicalReport, groupHex, type SpecimenValues } from '@/lib/specimen';
import { sha256Hex } from '@/lib/sha256';
import { Reveal } from './Reveal';
import { SealState } from './SealState';

const EASE = [0.16, 1, 0.3, 1] as const;

export function TamperTest({ sealed }: { sealed: string }) {
  const [values, setValues] = useState<SpecimenValues>(ORIGINAL_VALUES);
  const [live, setLive] = useState(sealed);
  const mounted = useRef(false);

  useEffect(() => {
    let cancelled = false;
    sha256Hex(canonicalReport(values)).then((hex) => {
      if (!cancelled) setLive(hex);
    });
    return () => {
      cancelled = true;
    };
  }, [values]);

  useEffect(() => {
    mounted.current = true;
  }, []);

  const matches = live === sealed;
  const edited = useMemo(
    () => (Object.keys(values) as (keyof SpecimenValues)[]).some((k) => values[k].trim() !== ORIGINAL_VALUES[k]),
    [values],
  );

  const set = (key: keyof SpecimenValues, v: string) =>
    setValues((prev) => ({ ...prev, [key]: v.replace(/[^\d.,<>]/g, '').slice(0, 6) }));

  return (
    <section
      id="tamper-test"
      aria-labelledby="tamper-title"
      className="mk-on-dark relative isolate overflow-hidden bg-ink-950 text-paper"
    >
      <div aria-hidden="true" className="mk-grain absolute inset-0 -z-10 opacity-60" />
      <div className="mk-container mk-section grid grid-cols-12 gap-x-6 gap-y-16">
        <div className="col-span-12 lg:col-span-5">
          <Reveal as="h2" id="tamper-title" className="mk-h2">
            Don’t take our word for it. Change a number.
          </Reveal>
          <Reveal delay={80} className="mk-body mt-8 max-w-[30rem] space-y-5 text-mist">
            <p>
              This report has a fingerprint, computed in your browser with SHA-256. Edit any value.
              Even one digit produces a completely different fingerprint, and that is how a doctor can tell a
              report was altered.
            </p>
          </Reveal>

          <Reveal delay={140} as="dl" className="mt-12 grid gap-8 border-t border-paper-base/15 pt-8 sm:grid-cols-2 lg:grid-cols-1 xl:grid-cols-2">
            <div>
              <dt className="mk-caption font-medium text-verdigris-bright">What a seal proves</dt>
              <dd className="mt-2 text-[0.9375rem] leading-relaxed text-paper-base/85">
                The file is exactly the one that was sealed, byte for byte.
              </dd>
            </div>
            <div>
              <dt className="mk-caption font-medium text-mist">What it doesn’t</dt>
              <dd className="mt-2 text-[0.9375rem] leading-relaxed text-paper-base/85">
                Who wrote it. Only a lab’s own digital signature can prove that.
              </dd>
            </div>
          </Reveal>
        </div>

        <div className="col-span-12 lg:col-span-6 lg:col-start-7">
          <Reveal y={40}>
            {/* The report — paper on ink, values are editable. */}
            <div className="rounded-[3px] bg-paper p-6 text-ink shadow-[0_50px_90px_-50px_rgba(0,0,0,0.9)] [--focus:#1f7a6d] sm:p-9">
              <div className="flex items-baseline justify-between gap-4 border-b border-ink-950/80 pb-3">
                <span>
                  <span className="mk-display block text-[1.3125rem] leading-tight">{SPECIMEN.title}</span>
                  <span className="mk-caption block font-normal text-muted">{SPECIMEN.issuer}</span>
                </span>
                <span className="mk-caption mk-num whitespace-nowrap font-code font-normal text-muted">04 Sep 2026</span>
              </div>

              <table className="mt-2 w-full border-collapse text-left">
                <caption className="sr-only">Editable test results. Changing any value changes the fingerprint.</caption>
                <thead>
                  <tr className="mk-caption text-muted">
                    <th scope="col" className="py-3 font-normal">Test</th>
                    <th scope="col" className="py-3 text-right font-normal">Result</th>
                    <th scope="col" className="hidden py-3 pl-6 text-right font-normal sm:table-cell">Range</th>
                  </tr>
                </thead>
                <tbody>
                  {SPECIMEN.values.map((v) => (
                    <ValueRow
                      key={v.key}
                      label={v.label}
                      unit={v.unit}
                      range={v.range}
                      value={values[v.key]}
                      original={ORIGINAL_VALUES[v.key]}
                      onChange={(next) => set(v.key, next)}
                    />
                  ))}
                </tbody>
              </table>

              <div className="mt-6 flex flex-wrap items-center justify-between gap-3">
                <p className="mk-caption font-normal text-muted">Tap a result to edit it.</p>
                {edited ? (
                  <button type="button" onClick={() => setValues(ORIGINAL_VALUES)} className="mk-link text-[0.9375rem] text-ink">
                    Restore the original
                  </button>
                ) : (
                  <button
                    type="button"
                    onClick={() => setValues({ ...ORIGINAL_VALUES, hba1c: '5.6' })}
                    className="mk-link text-[0.9375rem] text-ink"
                  >
                    Make the HbA1c look better
                  </button>
                )}
              </div>
            </div>

            {/* Fingerprints */}
            <div className="mt-10 space-y-6">
              <Fingerprint label={`Sealed by ${SPECIMEN.issuerShort} on ${SPECIMEN.collectedDisplay}`} hex={sealed} reference={sealed} animate={false} />
              <Fingerprint label="This file, right now" hex={live} reference={sealed} animate={mounted.current} />
            </div>

            {/* Verdict */}
            <div
              aria-live="polite"
              className={`mt-8 flex items-start gap-4 border-t pt-7 transition-colors duration-500 ${
                matches ? 'border-verdigris-bright/40' : 'border-vermilion-soft/50'
              }`}
            >
              <span className={matches ? 'text-verdigris-bright' : 'text-vermilion-soft'}>
                <SealState state={matches ? 'match' : 'mismatch'} size={46} />
              </span>
              <AnimatePresence mode="wait" initial={false}>
                <m.div
                  key={matches ? 'match' : 'mismatch'}
                  initial={{ opacity: 0, y: 8 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, y: -6, transition: { duration: 0.15 } }}
                  transition={{ duration: 0.4, ease: EASE }}
                >
                  <p className={`text-[1.125rem] font-medium ${matches ? 'text-verdigris-bright' : 'text-vermilion-soft'}`}>
                    {matches ? 'Matches the sealed copy.' : 'Doesn’t match the sealed copy.'}
                  </p>
                  <p className="mt-1 text-[0.9375rem] leading-relaxed text-mist">
                    {matches
                      ? `This is exactly the file ${SPECIMEN.issuerShort} sealed.`
                      : 'Something in this file changed after it was sealed. A doctor would see this immediately.'}
                  </p>
                </m.div>
              </AnimatePresence>
            </div>
          </Reveal>

          <p className="mk-caption mt-10 max-w-[34rem] font-normal text-mist">
            This demo hashes the report’s text in your browser. In MediChain the sealed fingerprint is salted and read
            directly from a public ledger, so it reveals nothing about the results.
          </p>
        </div>
      </div>
    </section>
  );
}

function ValueRow({
  label,
  unit,
  range,
  value,
  original,
  onChange,
}: {
  label: string;
  unit: string;
  range: string;
  value: string;
  original: string;
  onChange: (v: string) => void;
}) {
  const id = useId();
  const changed = value.trim() !== original;
  return (
    <tr className="border-t border-rule-warm">
      <th scope="row" className="py-3.5 pr-4 text-[0.9375rem] font-normal">
        <label htmlFor={id}>{label}</label>
      </th>
      <td className="py-2 text-right">
        <span className="inline-flex items-baseline justify-end gap-1.5">
          <input
            id={id}
            type="text"
            inputMode="decimal"
            autoComplete="off"
            spellCheck={false}
            value={value}
            onChange={(e) => onChange(e.target.value)}
            aria-describedby={`${id}-unit`}
            style={{ width: `${Math.max(2.4, value.length + 0.6)}ch` }}
            className={`mk-display mk-num min-h-[44px] border-b border-dashed bg-transparent text-right text-[1.25rem] transition-colors focus:border-solid ${
              changed ? 'border-vermilion-deep text-vermilion-deep' : 'border-ink-950/35 focus:border-verdigris'
            }`}
          />
          <span id={`${id}-unit`} className="mk-caption w-[3.25rem] text-left font-normal text-muted">
            {unit}
          </span>
        </span>
      </td>
      <td className="mk-caption mk-num hidden py-2 pl-6 text-right font-normal text-muted sm:table-cell">{range}</td>
    </tr>
  );
}

function Fingerprint({ label, hex, reference, animate }: { label: string; hex: string; reference: string; animate: boolean }) {
  const groups = groupHex(hex);
  const differs = hex !== reference;
  return (
    <div>
      <p className="mk-caption font-normal text-mist">{label}</p>
      <p className="sr-only">{hex}</p>
      <p aria-hidden="true" className="mk-num mt-2 grid grid-cols-4 gap-x-4 gap-y-1 font-code text-[0.8125rem] tracking-[0.03em] sm:text-[0.875rem]">
        {groups.map((g, gi) => (
          <span key={gi} className="whitespace-nowrap">
            {g.split('').map((ch, ci) => {
              const idx = gi * 8 + ci;
              const off = differs && ch !== reference[idx];
              return (
                <m.span
                  key={`${idx}-${ch}`}
                  initial={animate ? { opacity: 0, y: -5 } : false}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ duration: 0.3, ease: EASE, delay: animate ? idx * 0.006 : 0 }}
                  className={`inline-block ${off ? 'text-vermilion-soft' : 'text-paper-base/90'}`}
                >
                  {ch}
                </m.span>
              );
            })}
          </span>
        ))}
      </p>
    </div>
  );
}
