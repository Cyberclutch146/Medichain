import { groupHex } from '@/lib/specimen';
import { HelixBand } from './HelixBand';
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
    <section id="privacy" aria-labelledby="privacy-title" className="mk-on-dark relative isolate bg-ink-950 text-paper">
      <div aria-hidden="true" className="mk-grain absolute inset-0 -z-10 opacity-60" />
      <div className="mk-container mk-section">
        <div className="grid grid-cols-12 gap-x-6">
          <Reveal as="h2" id="privacy-title" className="mk-h2 col-span-12 lg:col-span-8">
            What the ledger knows, and what it never will.
          </Reveal>
        </div>

        <div className="mt-16 grid grid-cols-12 gap-x-6 border-t border-paper/60 lg:mt-20">
          <div className="col-span-12 border-b border-paper/15 py-10 md:col-span-5 md:border-b-0 md:py-12">
            <h3 className="mk-caption font-normal text-mist">On the public ledger</h3>
            <ul className="mt-6 space-y-3">
              {ON_LEDGER.map((item) => (
                <li key={item} className="mk-display text-[clamp(1.375rem,2.2vw,1.875rem)] leading-tight tracking-[-0.015em]">
                  {item}
                </li>
              ))}
            </ul>
            <p className="mk-num mt-10 font-code text-[0.8125rem] text-mist">
              0x{g[0]}…{g[7].slice(-4)}
            </p>
            <p className="mk-caption mt-1 font-normal text-mist">That is all a stranger can ever see.</p>
          </div>

          {/* The two strands: silver for what the ledger holds, verdigris for what stays in the vault.
              It takes the place of the column rule; on phones the columns stack and it is left out. */}
          <div className="relative hidden md:col-span-2 md:block">
            <HelixBand className="absolute inset-0" />
          </div>

          <div className="col-span-12 py-10 md:col-span-5 md:py-12">
            <h3 className="mk-caption font-normal text-verdigris-bright">Only in your encrypted vault</h3>
            <ul className="mt-6 space-y-3">
              {IN_VAULT.map((item) => (
                <li key={item} className="mk-display text-[clamp(1.375rem,2.2vw,1.875rem)] leading-tight tracking-[-0.015em]">
                  {item}
                </li>
              ))}
            </ul>
          </div>
        </div>

        <div className="grid grid-cols-12 gap-x-6 gap-y-10 border-t border-paper/15 pt-12">
          {SAFEGUARDS.map((s) => (
            <div key={s.title} className="col-span-12 md:col-span-4">
              <h3 className="text-[1.0625rem] font-normal">{s.title}</h3>
              <p className="mt-2 text-[0.9375rem] leading-relaxed text-mist">{s.body}</p>
            </div>
          ))}
        </div>

        <p className="mk-caption mt-14 max-w-[44rem] font-normal text-mist">
          Built for India’s Digital Personal Data Protection rules: consent you can see and withdraw, a log kept for a
          year, and erasure on request. Not legal advice; the prototype has not been audited.
        </p>
      </div>
    </section>
  );
}
