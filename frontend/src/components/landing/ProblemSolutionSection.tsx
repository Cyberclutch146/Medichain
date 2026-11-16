'use client';

import React from 'react';
import { FileX, ShieldCheck, Database, GitMerge, Lock, UserCheck } from 'lucide-react';

export function ProblemSolutionSection() {
  const pillars = [
    {
      title: 'Unified Biomarker Intelligence',
      subtitle: 'Eliminating fragmented lab binders',
      problem: 'Patients managing chronic illness visit multiple diagnostic chains. Each report is locked in a separate portal or physical paper binder.',
      solution: 'MediChain standardizes and synthesizes lab panels across competing diagnostic providers into one longitudinal trend curve.',
      icon: GitMerge,
    },
    {
      title: 'Cryptographic Integrity Anchors',
      subtitle: 'Ending unverifiable PDF attachments',
      problem: 'PDF reports forwarded over WhatsApp or email can be manipulated or forged with zero ability for hospitals or insurers to verify original provenance.',
      solution: 'Salted cryptographic commitments are anchored on public EVM ledgers. Any clinician can verify authenticity in seconds.',
      icon: ShieldCheck,
    },
    {
      title: 'Radical Patient Consent Control',
      subtitle: 'India DPDP Act 2025/2026 compliant',
      problem: 'Traditional portals lock patient records behind proprietary silos and share data silently without granular patient revocation.',
      solution: 'Client-side AES-256-GCM encryption gives you exclusive key ownership. Grant time-bounded 7-day doctor access and revoke it in one tap.',
      icon: Lock,
    },
  ];

  return (
    <section id="biomarkers" className="bg-surface rounded-2xl border border-rule p-6 sm:p-8 space-y-6">
      <div className="pb-4 border-b border-rule">
        <h2 className="text-xl sm:text-2xl font-semibold tracking-tight text-ink">
          Built for Real Clinical Care
        </h2>
        <p className="text-sm text-muted mt-1 max-w-xl">
          Replacing fragmented paper files and alterable attachments with provable digital health sovereignty.
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6 divide-y md:divide-y-0 md:divide-x divide-rule">
        {pillars.map((pillar, idx) => {
          const Icon = pillar.icon;
          return (
            <div key={pillar.title} className={`${idx > 0 ? 'pt-6 md:pt-0 md:pl-6' : ''} space-y-3`}>
              <div className="w-10 h-10 rounded-xl bg-paper border border-rule flex items-center justify-center text-verdigris">
                <Icon className="w-5 h-5" />
              </div>
              <h3 className="text-base font-semibold text-ink leading-snug">
                {pillar.title}
              </h3>
              <p className="text-xs text-muted leading-relaxed">
                <strong className="text-ink font-medium block mb-1">Today's Reality:</strong>
                {pillar.problem}
              </p>
              <p className="text-xs text-ink leading-relaxed bg-paper/50 p-3 rounded-lg border border-rule/60">
                <strong className="text-verdigris font-semibold block mb-0.5">MediChain Standard:</strong>
                {pillar.solution}
              </p>
            </div>
          );
        })}
      </div>
    </section>
  );
}
