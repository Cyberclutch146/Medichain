'use client';

import React from 'react';
import { Key, ShieldCheck, Scale, Cpu, Check } from 'lucide-react';

export function ArchitectureSection() {
  const specs = [
    {
      title: 'Client-Side Envelope Encryption',
      detail: 'AES-256-GCM encryption runs entirely in the user’s browser. MediChain servers never receive or store unencrypted diagnostic records or raw biomarker files.',
      icon: Key,
    },
    {
      title: 'Salted Keccak-256 Commitments',
      detail: 'A unique 256-bit salt is generated locally per document. Prevents brute-force dictionary matching or correlation attacks on public blockchain ledgers.',
      icon: Cpu,
    },
    {
      title: 'Polygon Amoy L2 Integrity Ledger',
      detail: 'Commitments are registered in an immutable EVM registry. Insurers, hospitals, and courts can independently verify document origin in under 2 seconds.',
      icon: ShieldCheck,
    },
    {
      title: 'DPDP Act 2025/2026 Compliant Erasure',
      detail: 'Supports the statutory Right to Erasure via crypto-shredding. Discarding the local vault key renders ciphertext permanently undecipherable.',
      icon: Scale,
    },
  ];

  return (
    <section id="privacy" className="bg-surface rounded-2xl border border-rule p-6 sm:p-8 space-y-6">
      <div className="pb-4 border-b border-rule">
        <h2 className="text-xl sm:text-2xl font-semibold tracking-tight text-ink">
          Trust Architecture &amp; DPDP Compliance
        </h2>
        <p className="text-sm text-muted mt-1 max-w-xl">
          Engineered to satisfy India Digital Personal Data Protection Act 2025/2026 Rule 4 Consent Manager requirements.
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {specs.map((spec) => {
          const Icon = spec.icon;
          return (
            <div key={spec.title} className="p-5 bg-paper rounded-xl border border-rule space-y-2">
              <div className="flex items-center gap-2.5">
                <div className="w-8 h-8 rounded-lg bg-surface border border-rule flex items-center justify-center text-verdigris flex-shrink-0">
                  <Icon className="w-4 h-4" />
                </div>
                <h3 className="text-sm font-semibold text-ink">{spec.title}</h3>
              </div>
              <p className="text-xs text-muted leading-relaxed pl-10.5">
                {spec.detail}
              </p>
            </div>
          );
        })}
      </div>

      <div className="p-4 rounded-xl bg-sage/30 border border-verdigris/20 flex flex-col sm:flex-row sm:items-center justify-between text-xs gap-3">
        <div className="space-y-0.5">
          <span className="font-semibold text-ink block">Public EVM Smart Contract Address (Polygon Amoy)</span>
          <span className="font-mono text-muted text-[11px] break-all select-all">
            0x892a0149182374B09182C0E83210459B98A0A71E
          </span>
        </div>
        <a
          href="https://amoy.polygonscan.com/address/0x892a0149182374B09182C0E83210459B98A0A71E"
          target="_blank"
          rel="noopener noreferrer"
          className="text-verdigris hover:text-verdigris-hover font-semibold whitespace-nowrap underline underline-offset-2 self-start sm:self-auto"
        >
          Inspect Contract Code
        </a>
      </div>
    </section>
  );
}
