import { Reveal } from './Reveal';
import { SealMark } from './marks';

interface Slip {
  date: string;
  title: string;
  source: string;
  value: string;
}

/** Asha's records, oldest first. */
const SLIPS: Slip[] = [
  { date: '22 Oct 25', title: 'Lipid profile', source: 'Dr. Lal PathLabs', value: 'LDL 132' },
  { date: '22 Oct 25', title: 'HbA1c', source: 'Dr. Lal PathLabs', value: '8.6 %' },
  { date: '12 Jan 26', title: 'Prescription', source: 'Dr. Mehta, clinic', value: 'Metformin' },
  { date: '18 Mar 26', title: 'HbA1c', source: 'Apollo Diagnostics', value: '8.0 %' },
  { date: '4 Sep 26', title: 'Glycemic panel', source: 'City Diagnostics', value: '7.4 %' },
];

export function FolderToRecord() {
  return (
    <section aria-labelledby="folder-title" className="mk-paper-grain relative bg-paper text-ink">
      <div className="mk-container mk-section grid grid-cols-12 gap-x-6 gap-y-14">
        <div className="col-span-12 lg:col-span-5">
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

        <div className="col-span-12 lg:col-span-6 lg:col-start-7">
          {/* The ordered record: each sealed report hangs from one timeline rule. */}
          <ol aria-label="Asha's sealed reports, oldest first" className="relative space-y-4">
            <span aria-hidden="true" className="absolute bottom-9 left-[7px] top-9 w-px bg-verdigris" />
            {SLIPS.map((slip) => (
              <li key={slip.title + slip.date} className="relative pl-8">
                <span className="absolute left-0 top-[29px] grid h-[15px] w-[15px] place-items-center rounded-full bg-paper text-verdigris">
                  <SealMark size={15} animate={false} />
                  <span className="sr-only">Sealed: </span>
                </span>
                <div className="grid h-[72px] max-w-[28rem] grid-cols-[1fr_auto] items-center gap-x-4 rounded-[3px] border border-rule-warm bg-white px-4 shadow-[0_1px_0_rgb(var(--color-ink-950-rgb)/0.06)] sm:grid-cols-[4.75rem_1fr_auto] sm:px-5">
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
              </li>
            ))}
          </ol>
          <p className="mk-caption mt-5 pl-8 font-normal text-muted">Five reports. Three labs. One sealed history.</p>
        </div>
      </div>
    </section>
  );
}
