import { Reveal } from './Reveal';
import { SealMark } from './marks';

interface Row {
  name: string;
  latest: string;
  unit: string;
  change: string;
  note: string;
  noteTone: 'trust' | 'caution' | 'neutral';
  series: number[];
  source: string;
}

const ROWS: Row[] = [
  { name: 'HbA1c', latest: '7.4', unit: '%', change: '−0.6', note: 'Beyond normal variation', noteTone: 'trust', series: [8.6, 8.0, 7.4], source: 'City, p1' },
  { name: 'Fasting glucose', latest: '138', unit: 'mg/dL', change: '−8', note: 'Within normal variation', noteTone: 'neutral', series: [152, 146, 138], source: 'City, p1' },
  { name: 'Serum creatinine', latest: '1.3', unit: 'mg/dL', change: '+0.1', note: 'Flagged high by the lab', noteTone: 'caution', series: [1.1, 1.2, 1.3], source: 'City, p2' },
  { name: 'eGFR', latest: '78', unit: 'mL/min', change: '−4', note: 'Calculated', noteTone: 'neutral', series: [86, 82, 78], source: 'City, p2' },
];

const toneClass = { trust: 'text-verdigris-deep', caution: 'text-amber', neutral: 'text-muted' } as const;

function Sparkline({ series }: { series: number[] }) {
  const w = 72;
  const h = 22;
  const min = Math.min(...series);
  const max = Math.max(...series);
  const pts = series.map((v, i) => [(i / (series.length - 1)) * (w - 4) + 2, h - 3 - ((v - min) / (max - min || 1)) * (h - 6)]);
  const d = pts.map(([x, y], i) => `${i ? 'L' : 'M'}${x.toFixed(1)} ${y.toFixed(1)}`).join(' ');
  const [lx, ly] = pts[pts.length - 1];
  return (
    <svg aria-hidden="true" width={w} height={h} viewBox={`0 0 ${w} ${h}`} className="mk-spark overflow-visible text-ink">
      <path d={d} fill="none" stroke="currentColor" strokeWidth="1.25" strokeLinecap="round" strokeLinejoin="round" pathLength={1} />
      <circle cx={lx} cy={ly} r="2.25" fill="currentColor" />
    </svg>
  );
}

export function ClinicianBrief() {
  return (
    <section id="for-doctors" aria-labelledby="doctors-title" className="mk-paper-grain relative bg-paper text-ink">
      <div className="mk-container mk-section grid grid-cols-12 gap-x-6 gap-y-16">
        {/* Copy sits on the right: the document leads, as it would on a doctor's desk. */}
        <div className="col-span-12 lg:order-2 lg:col-span-4 lg:col-start-9 lg:self-center">
          <Reveal as="h2" id="doctors-title" className="mk-h2">
            Your doctor gets the trend, not the folder.
          </Reveal>
          <Reveal delay={80} className="mk-body mt-8 text-ink-950/75">
            <p>
              Before Asha walks in, Dr. Rao reads one page: what changed, whether it changed more than normal
              day-to-day variation, and where every number came from.
            </p>
          </Reveal>
          <Reveal delay={140} as="ul" className="mt-10 border-t border-ink-950/15">
            {[
              'Every sentence points to the page it came from.',
              'Changes are weighed against normal variation, not guessed at.',
              'Nothing on it is a diagnosis. That stays with the doctor.',
            ].map((line) => (
              <li key={line} className="border-b border-ink-950/15 py-4 text-[0.9375rem] leading-relaxed text-ink-950/85">
                {line}
              </li>
            ))}
          </Reveal>
        </div>

        <Reveal y={48} className="col-span-12 lg:order-1 lg:col-span-7">
          <figure
            aria-label="Example pre-consultation brief for Asha Sharma, generated from six sealed reports."
            className="rounded-[3px] border border-rule-warm bg-white px-6 py-8 shadow-[0_40px_80px_-50px_rgba(11,20,22,0.45)] sm:px-10 sm:py-10"
          >
            <header className="flex flex-wrap items-end justify-between gap-x-6 gap-y-3 border-b border-ink pb-5">
              <div>
                <p className="mk-caption font-normal text-muted">Pre-consult brief</p>
                <p className="mk-display mt-1 text-[1.75rem] leading-none tracking-[-0.02em]">Asha Sharma</p>
              </div>
              <dl className="mk-caption grid grid-cols-[auto_auto] gap-x-4 gap-y-0.5 font-normal text-muted">
                <dt>Age</dt>
                <dd className="mk-num text-ink">44</dd>
                <dt>Condition</dt>
                <dd className="text-ink">Type 2 diabetes</dd>
                <dt>Access</dt>
                <dd className="mk-num text-ink">Until 25 Nov</dd>
              </dl>
            </header>

            <div className="mt-7">
              <p className="mk-caption font-normal text-muted">What changed since 18 March</p>
              <p className="mk-display mt-3 text-[1.1875rem] leading-[1.55] text-ink-950/90 sm:text-[1.25rem]">
                HbA1c fell from 8.0% to 7.4%, more than normal variation would explain.
                <Cite n={1} /> Serum creatinine is 1.3 mg/dL, flagged high by the lab.
                <Cite n={2} />
              </p>
            </div>

            <div className="mt-8 overflow-hidden">
              <table className="w-full border-collapse text-left">
                <thead>
                  <tr className="mk-caption border-b border-rule-warm text-muted">
                    <th scope="col" className="py-2.5 font-normal">Test</th>
                    <th scope="col" className="py-2.5 text-right font-normal">Latest</th>
                    <th scope="col" className="hidden py-2.5 pl-5 text-right font-normal sm:table-cell">Change</th>
                    <th scope="col" className="hidden py-2.5 pl-6 font-normal md:table-cell">Trend</th>
                    <th scope="col" className="hidden py-2.5 pl-4 text-right font-normal sm:table-cell">Source</th>
                  </tr>
                </thead>
                <tbody>
                  {ROWS.map((r) => (
                    <tr key={r.name} className="border-b border-rule-warm align-top">
                      <th scope="row" className="py-3.5 pr-3 font-normal">
                        <span className="block text-[0.9375rem]">{r.name}</span>
                        <span className={`mk-caption block font-normal ${toneClass[r.noteTone]}`}>{r.note}</span>
                      </th>
                      <td className="mk-num whitespace-nowrap py-3.5 text-right text-[0.9375rem]">
                        {r.latest} <span className="mk-caption font-normal text-muted">{r.unit}</span>
                      </td>
                      <td className="mk-num hidden py-3.5 pl-5 text-right text-[0.9375rem] sm:table-cell">{r.change}</td>
                      <td className="hidden py-3.5 pl-6 md:table-cell">
                        <Sparkline series={r.series} />
                      </td>
                      <td className="mk-caption hidden whitespace-nowrap py-3.5 pl-4 text-right font-normal text-verdigris-deep underline decoration-verdigris-deep/40 underline-offset-4 sm:table-cell">
                        {r.source}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <figcaption className="mt-7 flex items-center gap-3 text-verdigris-deep">
              <SealMark size={22} animate={false} />
              <span className="mk-caption font-medium">Written from 6 sealed reports. Every line links to its source page.</span>
            </figcaption>
          </figure>
        </Reveal>
      </div>
    </section>
  );
}

function Cite({ n }: { n: number }) {
  return (
    <sup className="mx-0.5 inline-grid h-[1.15rem] min-w-[1.15rem] -translate-y-0.5 place-items-center rounded-[2px] border border-verdigris-deep/45 px-1 font-text text-[0.6875rem] font-medium not-italic text-verdigris-deep">
      <span className="sr-only">source </span>
      {n}
    </sup>
  );
}
