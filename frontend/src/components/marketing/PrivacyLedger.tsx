import { groupHex } from '@/lib/specimen';
import { Reveal } from './Reveal';

const ON_LEDGER = ['A fingerprint of the file', 'The moment it was sealed', 'The address that sealed it'];
const IN_VAULT = ['Your name and ABHA number', 'Every test result', 'The files themselves', 'Who you shared them with, and when'];

const SAFEGUARDS = [
  {
    title: 'Encrypted per file',
    body: 'Each report is locked with its own key (AES-256-GCM) before it is stored. A leaked storage bucket holds nothing readable.',
  },
  {
    title: 'Salted fingerprints',
    body: 'A random salt is mixed into every fingerprint, so no one can guess a report’s contents from the ledger.',
  },
  {
    title: 'Deletion that means it',
    body: 'Close your account and the keys are destroyed. The ledger entry then points to nothing at all.',
  },
];

export function PrivacyLedger({ fingerprint }: { fingerprint: string }) {
  const g = groupHex(fingerprint);
  return (
    <section id="privacy" aria-labelledby="privacy-title" className="mk-paper-grain relative bg-paper-2 text-ink">
      <div className="mk-container mk-section">
        <div className="grid grid-cols-12 gap-x-6">
          <Reveal as="h2" id="privacy-title" className="mk-h2 col-span-12 lg:col-span-8">
            What the ledger knows, and what it never will.
          </Reveal>
        </div>

        <div className="mt-16 grid grid-cols-12 gap-x-6 border-t border-ink lg:mt-20">
          <Reveal className="col-span-12 border-b border-ink-950/15 py-10 md:col-span-6 md:border-b-0 md:border-r md:py-12 md:pr-10">
            <h3 className="mk-caption font-medium text-muted">On the public ledger</h3>
            <ul className="mt-6 space-y-3">
              {ON_LEDGER.map((item) => (
                <li key={item} className="mk-display text-[clamp(1.375rem,2.2vw,1.875rem)] leading-tight tracking-[-0.015em]">
                  {item}
                </li>
              ))}
            </ul>
            <p className="mk-num mt-10 font-code text-[0.8125rem] text-ink-950/75">
              0x{g[0]}…{g[7].slice(-4)}
            </p>
            <p className="mk-caption mt-1 font-normal text-muted">That is all a stranger can ever see.</p>
          </Reveal>

          <Reveal delay={100} className="col-span-12 py-10 md:col-span-6 md:py-12 md:pl-10">
            <h3 className="mk-caption font-medium text-verdigris-deep">Only in your encrypted vault</h3>
            <ul className="mt-6 space-y-3">
              {IN_VAULT.map((item) => (
                <li key={item} className="mk-display text-[clamp(1.375rem,2.2vw,1.875rem)] leading-tight tracking-[-0.015em]">
                  {item}
                </li>
              ))}
            </ul>
          </Reveal>
        </div>

        <div className="grid grid-cols-12 gap-x-6 gap-y-10 border-t border-ink-950/15 pt-12">
          {SAFEGUARDS.map((s, i) => (
            <Reveal key={s.title} delay={i * 90} className="col-span-12 md:col-span-4">
              <h3 className="text-[1.0625rem] font-medium">{s.title}</h3>
              <p className="mt-2 text-[0.9375rem] leading-relaxed text-ink-950/75">{s.body}</p>
            </Reveal>
          ))}
        </div>

        <p className="mk-caption mt-14 max-w-[44rem] font-normal text-muted">
          Built for India’s Digital Personal Data Protection rules: consent you can see and withdraw, a log kept for a
          year, and erasure on request. Not legal advice; the prototype has not been audited.
        </p>
      </div>
    </section>
  );
}
