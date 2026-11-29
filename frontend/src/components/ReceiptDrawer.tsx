'use client';

import React, { useEffect, useRef } from 'react';
import { CryptographicReceipt } from '../types';
import { X } from 'lucide-react';
import { groupHex } from '../lib/specimen';
import { CopyButton } from './CopyButton';
import { closeOnBackdropClick } from './ReportDetailModal';
import { Arrow, SealMark } from './marketing/marks';

interface ReceiptDrawerProps {
  receipt: CryptographicReceipt | null;
  isOpen: boolean;
  onClose: () => void;
}

function HashRow({ label, value }: { label: string; value: string }) {
  const hex = value.replace(/^0x/, '');
  return (
    <div className="border-b border-paper/10 py-4">
      <dt className="mk-caption text-mist">{label}</dt>
      <dd className="mt-2 flex items-start gap-2">
        <span className="mk-num grid flex-1 grid-cols-4 gap-x-3 gap-y-1 font-code text-[0.8125rem] text-paper/90 sm:text-[0.875rem]">
          {groupHex(hex).map((g, i) => (
            <span key={i}>{g}</span>
          ))}
        </span>
        <CopyButton value={value} label={label} />
      </dd>
    </div>
  );
}

/** Right-hand sheet in the ink world of the landing page; it stacks above the report dialog. */
export function ReceiptDrawer({ receipt, isOpen, onClose }: ReceiptDrawerProps) {
  const ref = useRef<HTMLDialogElement>(null);
  const last = useRef<CryptographicReceipt | null>(null);
  if (receipt) last.current = receipt;
  const shown = receipt ?? last.current;

  useEffect(() => {
    const dialog = ref.current;
    if (!dialog) return;
    if (isOpen && receipt && !dialog.open) dialog.showModal();
    else if (!isOpen && dialog.open) dialog.close();
  }, [isOpen, receipt]);

  return (
    <dialog
      ref={ref}
      aria-labelledby="receipt-drawer-title"
      onClose={onClose}
      onClick={closeOnBackdropClick}
      className="mc-sheet mk-on-dark my-0 ml-auto mr-0 h-dvh max-h-dvh w-full max-w-lg border-0 bg-ink-950 p-0 text-paper"
    >
      {shown && (
        <div className="flex h-full flex-col">
          <div className="flex-1 overflow-y-auto p-6 sm:p-9">
            <div className="flex items-start justify-between gap-3">
              <div className="flex items-center gap-3 text-verdigris-bright">
                <SealMark size={36} delay={200} />
                <div>
                  <h2 id="receipt-drawer-title" className="mk-display text-[1.625rem] leading-tight text-paper">
                    Receipt
                  </h2>
                  <p className="mk-caption text-mist">
                    {shown.networkName}, block <span className="mk-num font-code">{shown.blockNumber.toLocaleString('en-IN')}</span>
                  </p>
                </div>
              </div>
              <button
                type="button"
                onClick={() => ref.current?.close()}
                className="-mr-2 flex h-11 w-11 items-center justify-center rounded-[3px] text-mist transition duration-quick ease-standard hover:bg-paper/10 hover:text-paper active:scale-[0.97]"
                aria-label="Close receipt"
              >
                <X className="h-5 w-5" aria-hidden="true" />
              </button>
            </div>

            <p className="mt-6 text-[0.9375rem] leading-relaxed text-paper/80">
              The ledger holds a salted fingerprint of this file and nothing else. No names or results are written to it.
            </p>

            <dl className="mt-6 border-t border-paper/10">
              <HashRow label="File fingerprint (SHA-256)" value={shown.fileHashSha256} />
              <HashRow label="Salted commitment (Keccak-256)" value={shown.saltedCommitmentKeccak256} />
              <HashRow label="Salt, kept in your vault" value={shown.saltHex} />
              <div className="border-b border-paper/10 py-4">
                <dt className="mk-caption text-mist">Contract</dt>
                <dd className="mt-2 flex items-center gap-2">
                  <span className="mk-num flex-1 break-all font-code text-[0.8125rem] text-paper/90">{shown.smartContractAddress}</span>
                  <CopyButton value={shown.smartContractAddress} label="Contract address" />
                </dd>
              </div>
            </dl>

            {shown.transactionHash && shown.networkName.startsWith('Polygon Amoy') && (
            <a
              href={`https://amoy.polygonscan.com/tx/${shown.transactionHash}`}
              target="_blank"
              rel="noopener noreferrer"
              className="mk-link mt-6 text-[0.9375rem] text-paper"
            >
              Open the transaction on Polygonscan
              <Arrow size={16} />
              <span className="sr-only">(opens in a new tab)</span>
            </a>
            )}
          </div>

          <div className="flex justify-end border-t border-paper/10 p-4 sm:px-9">
            <button type="button" onClick={() => ref.current?.close()} className="mk-btn mk-btn--light">
              Close
            </button>
          </div>
        </div>
      )}
    </dialog>
  );
}
