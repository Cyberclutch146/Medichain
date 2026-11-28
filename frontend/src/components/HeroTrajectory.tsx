'use client';

import React, { useEffect, useState } from 'react';
import { BiomarkerPoint } from '../types';
import type { ApiSignificance } from '../lib/api';
import { chartDomain } from '../lib/trend';
import { SealMark } from './marketing/marks';

interface HeroTrajectoryProps {
  points: BiomarkerPoint[];
  significance?: ApiSignificance | null;
}

const TARGET = 7.0; // HbA1c target for managed type 2 diabetes, as printed on the lab reports
const PAD_X = 7; // % of width kept clear at each side for labels
const PAD_TOP = 18;
const PAD_BOTTOM = 18;

// The dealt moment: the line draws, then the newest result seals. Once per page load (Plan 06, M6).
let drawnThisLoad = false;

export function HeroTrajectory({ points, significance = null }: HeroTrajectoryProps) {
  const [selectedIdx, setSelectedIdx] = useState(points.length - 1);
  const [draw] = useState(() => !drawnThisLoad);
  useEffect(() => {
    drawnThisLoad = true;
  }, []);

  if (points.length === 0) {
    return (
      <section aria-labelledby="trend-title">
        <h2 id="trend-title" className="mk-display text-[1.75rem] leading-tight">HbA1c</h2>
        <p className="mk-body mt-3 text-ink-950/75">The trend appears here once a report with an HbA1c result is added.</p>
      </section>
    );
  }

  const values = points.map((p) => p.value);
  const current = points[selectedIdx] ?? points[points.length - 1];
  const lastIdx = points.length - 1;
  const [min, max] = chartDomain(values, TARGET);
  const x = (i: number) => (points.length === 1 ? 50 : PAD_X + (i / lastIdx) * (100 - 2 * PAD_X));
  const y = (v: number) => PAD_TOP + ((max - v) / (max - min)) * (100 - PAD_TOP - PAD_BOTTOM);
  const plotBottom = 100 - PAD_BOTTOM;
  const targetY = y(TARGET);

  const pathD = points
    .map((p, i) => {
      if (i === 0) return `M ${x(0)} ${y(p.value)}`;
      const mid = (x(i - 1) + x(i)) / 2;
      return `C ${mid} ${y(points[i - 1].value)}, ${mid} ${y(p.value)}, ${x(i)} ${y(p.value)}`;
    })
    .join(' ');

  return (
    <section aria-labelledby="trend-title">
      <div className="flex flex-wrap items-end justify-between gap-x-8 gap-y-4 border-b border-ink pb-4">
        <div>
          <h2 id="trend-title" className="mk-display text-[clamp(1.625rem,2.6vw,2.25rem)] font-[400] leading-tight tracking-[-0.015em]">
            HbA1c since {points[0].displayDate}
          </h2>
          {significance && (
            <p className="mt-1.5 text-[0.9375rem] text-ink-950/80">
              {significance.text}
              {significance.comparability.same_lab === false && ' (Different labs — compare with care.)'}
              {significance.personal_baseline && (
                <span className="ml-2 text-muted">
                  Usual band {significance.personal_baseline.band_low}–{significance.personal_baseline.band_high}%.
                </span>
              )}
            </p>
          )}
        </div>
        <p key={current.date} className="mc-swap flex items-baseline gap-3" aria-live="polite">
          <span className="mk-display mk-num text-[2.25rem] leading-none tracking-[-0.02em]">
            {current.value.toFixed(1)}
            <span className="ml-0.5 text-[1.125rem]">%</span>
          </span>
          <span className="mk-caption text-muted">
            {current.lab} · <span className="mk-num font-code">{current.displayDate}</span>
          </span>
        </p>
      </div>

      <div
        role="group"
        aria-label={`HbA1c results: ${points.map((p) => `${p.value}% in ${p.displayDate}`).join(', ')}. Target is below ${TARGET}%.`}
        className="relative mt-6 h-64 sm:h-80 [container-type:size]"
      >
        <svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true" className="absolute inset-0 h-full w-full overflow-visible">
          <rect x="0" y={targetY} width="100" height={plotBottom - targetY} fill="rgb(var(--color-sage-rgb) / 0.55)" />
          {[0.25, 0.5, 0.75].map((f) => (
            <line key={f} x1="0" x2="100" y1={PAD_TOP + f * (plotBottom - PAD_TOP)} y2={PAD_TOP + f * (plotBottom - PAD_TOP)} stroke="rgb(var(--color-ink-950-rgb) / 0.07)" strokeWidth="1" vectorEffect="non-scaling-stroke" />
          ))}
          <line x1="0" x2="100" y1={plotBottom} y2={plotBottom} stroke="rgb(var(--color-ink-950-rgb) / 0.35)" strokeWidth="1" vectorEffect="non-scaling-stroke" />
        </svg>
        {/* The line draws by a left-to-right wipe: dash tricks break on a stretched, non-scaling stroke. */}
        <svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true" className={`absolute inset-0 h-full w-full overflow-visible ${draw ? 'mc-wipe' : ''}`}>
          <path d={pathD} fill="none" stroke="var(--color-verdigris)" strokeWidth="2.5" strokeLinecap="round" vectorEffect="non-scaling-stroke" />
        </svg>

        <p aria-hidden="true" className="mk-caption absolute right-0 font-medium text-verdigris-deep" style={{ top: `calc(${targetY}% + 8px)` }}>
          Target below {TARGET.toFixed(1)} %
        </p>

        {/* Selection halo glides between points: transform only, in container units. */}
        <span
          aria-hidden="true"
          className="absolute left-0 top-0 -ml-[14px] -mt-[14px] h-7 w-7 rounded-full bg-verdigris/20 transition-transform duration-standard ease-move motion-reduce:transition-none"
          style={{ transform: `translate(${x(selectedIdx)}cqw, ${y(current.value)}cqh)` }}
        />

        <ol className="absolute inset-0">
          {points.map((point, i) => {
            const selected = i === selectedIdx;
            const latest = i === lastIdx;
            return (
              <li key={point.date} className="absolute -translate-x-1/2 -translate-y-1/2" style={{ left: `${x(i)}%`, top: `${y(point.value)}%` }}>
                <span aria-hidden="true" className="mk-display mk-num absolute bottom-full left-1/2 mb-1 -translate-x-1/2 whitespace-nowrap text-[1rem]">
                  {point.value.toFixed(1)}
                </span>
                <button
                  type="button"
                  aria-pressed={selected}
                  aria-label={`${point.displayDate}: HbA1c ${point.value}% from ${point.lab}`}
                  onClick={() => setSelectedIdx(i)}
                  className="group flex h-11 w-11 items-center justify-center rounded-full"
                >
                  {latest ? (
                    <span className="block rounded-full bg-paper text-verdigris transition-transform duration-quick ease-enter group-hover:scale-110">
                      <SealMark size={22} animate={draw} delay={650} />
                    </span>
                  ) : (
                    <span className={`block h-3 w-3 rounded-full border-[2.5px] border-verdigris transition-transform duration-quick ease-enter group-hover:scale-125 ${selected ? 'bg-verdigris' : 'bg-paper'}`} />
                  )}
                </button>
              </li>
            );
          })}
        </ol>

        <ol aria-hidden="true">
          {points.map((point, i) => (
            <li
              key={point.date}
              className={`mk-num absolute bottom-0 -translate-x-1/2 whitespace-nowrap font-code text-[0.8125rem] ${i === selectedIdx ? 'text-ink' : 'text-muted'}`}
              style={{ left: `${x(i)}%` }}
            >
              {point.displayDate}
            </li>
          ))}
        </ol>
      </div>
    </section>
  );
}
