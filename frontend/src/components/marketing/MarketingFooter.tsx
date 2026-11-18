import Link from 'next/link';
import { NAV_LINKS } from './navLinks';
import { Wordmark } from './marks';

export function MarketingFooter() {
  return (
    <footer className="mk-on-dark relative bg-ink-950 text-paper">
      <div className="mk-container border-t border-paper-base/[0.12] pb-10 pt-16">
        <div className="grid grid-cols-12 gap-x-6 gap-y-12">
          <div className="col-span-12 lg:col-span-4">
            <Wordmark />
            <p className="mt-5 max-w-[24rem] text-[0.9375rem] leading-relaxed text-mist">
              Verifiable health records for India. Sealed reports, a log of every view, and the trend on one page.
            </p>
          </div>

          <nav aria-label="Footer" className="col-span-6 sm:col-span-4 lg:col-span-2 lg:col-start-6">
            <h2 className="mk-caption font-medium text-mist">On this page</h2>
            <ul className="mt-4 space-y-2.5">
              {NAV_LINKS.map((l) => (
                <li key={l.id}>
                  <a href={`#${l.id}`} className="mk-navlink text-[0.9375rem] text-paper-base/85 hover:text-paper">
                    {l.label}
                  </a>
                </li>
              ))}
            </ul>
          </nav>

          <div className="col-span-6 sm:col-span-4 lg:col-span-2">
            <h2 className="mk-caption font-medium text-mist">Prototype</h2>
            <ul className="mt-4 space-y-2.5">
              <li>
                <Link href="/dashboard" className="mk-navlink text-[0.9375rem] text-paper-base/85 hover:text-paper">
                  Patient vault
                </Link>
              </li>
              <li>
                <a href="#top" className="mk-navlink text-[0.9375rem] text-paper-base/85 hover:text-paper">
                  Back to top
                </a>
              </li>
            </ul>
          </div>

          <div className="col-span-12 sm:col-span-4 lg:col-span-3 lg:col-start-10">
            <h2 className="mk-caption font-medium text-mist">Please note</h2>
            <p className="mt-4 text-[0.875rem] leading-relaxed text-paper-base/75">
              A working prototype using synthetic patient data and the Polygon Amoy test network. MediChain does not
              give medical advice.
            </p>
          </div>
        </div>

        <div className="mk-caption mt-16 flex flex-col gap-3 border-t border-paper-base/[0.12] pt-6 font-normal text-mist sm:flex-row sm:items-center sm:justify-between">
          <p>© 2026 MediChain AI</p>
          <p>
            Photography via{' '}
            <a href="https://unsplash.com/license" className="underline decoration-mist/50 underline-offset-4 hover:text-paper" rel="noopener noreferrer" target="_blank">
              Unsplash
            </a>
            , toned in-house.
          </p>
        </div>
      </div>
    </footer>
  );
}
