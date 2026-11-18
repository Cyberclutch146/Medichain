import { Reveal } from './Reveal';

const PRINCIPLES = [
  {
    not: 'Not a diagnosis engine.',
    but: 'It describes your results in plain words. Interpreting them stays with your doctor.',
  },
  {
    not: 'Not another PDF locker.',
    but: 'Storage is the easy part. MediChain proves each report and puts your history in order.',
  },
  {
    not: 'Not health data on a blockchain.',
    but: 'Only fingerprints are public. Your records stay encrypted, and stay yours.',
  },
];

export function Principles() {
  return (
    <section aria-labelledby="principles-title" className="mk-paper-grain relative bg-paper text-ink">
      <div className="mk-container mk-section">
        <h2 id="principles-title" className="mk-caption font-medium text-muted">
          What MediChain is not
        </h2>
        <ul className="mt-8 border-t border-ink">
          {PRINCIPLES.map((p, i) => (
            <Reveal
              as="li"
              key={p.not}
              delay={i * 70}
              className="grid grid-cols-12 items-baseline gap-x-6 gap-y-3 border-b border-ink-950/15 py-9 lg:py-11"
            >
              <p className="mk-display col-span-12 text-[clamp(1.875rem,4vw,3.5rem)] font-[380] leading-[1.04] tracking-[-0.025em] lg:col-span-7">
                {p.not}
              </p>
              <p className="col-span-12 max-w-[26rem] text-[1.0625rem] leading-relaxed text-ink-950/75 lg:col-span-4 lg:col-start-9">
                {p.but}
              </p>
            </Reveal>
          ))}
        </ul>
      </div>
    </section>
  );
}
