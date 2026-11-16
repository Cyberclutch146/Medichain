'use client';

import React from 'react';
import Link from 'next/link';
import { HeroTrajectory } from '../HeroTrajectory';
import { HBA1C_TRAJECTORY } from '../../data/mockData';
import { ArrowRight, Sparkles, TrendingDown, Clock, ShieldCheck } from 'lucide-react';

export function BiomarkerTrajectoryShowcase() {
  return (
    <section className="bg-surface rounded-2xl border border-rule p-6 sm:p-8 space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-baseline justify-between gap-3 pb-4 border-b border-rule">
        <div>
          <h2 className="text-xl sm:text-2xl font-semibold tracking-tight text-ink">
            Longitudinal Glycemic Trajectory
          </h2>
          <p className="text-sm text-muted mt-1 max-w-xl">
            Synthesizing quarterly diagnostic reports from multiple competing diagnostic labs into one actionable clinical curve.
          </p>
        </div>
        <Link
          href="/dashboard"
          className="text-xs text-verdigris hover:text-verdigris-hover font-semibold flex items-center gap-1 self-start"
        >
          <span>Try in Patient Vault</span>
          <ArrowRight className="w-3.5 h-3.5" />
        </Link>
      </div>

      {/* Embedded calm trajectory */}
      <div className="pt-2">
        <HeroTrajectory points={HBA1C_TRAJECTORY} />
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 pt-2 text-xs">
        <div className="p-4 bg-paper rounded-xl border border-rule">
          <div className="flex items-center gap-2 text-ink font-semibold mb-1">
            <Clock className="w-4 h-4 text-verdigris" />
            <span>Saves 3–5 Minutes per Visit</span>
          </div>
          <p className="text-muted leading-relaxed">
            Doctors review a single chronological curve instead of opening 4 disparate laboratory PDFs during an 8-minute consult.
          </p>
        </div>

        <div className="p-4 bg-paper rounded-xl border border-rule">
          <div className="flex items-center gap-2 text-ink font-semibold mb-1">
            <TrendingDown className="w-4 h-4 text-verdigris" />
            <span>Automatic Delta Calculations</span>
          </div>
          <p className="text-muted leading-relaxed">
            Biomarker deltas (-1.2% HbA1c drop) are calculated mathematically, standardizing measurement units across different lab methodologies.
          </p>
        </div>

        <div className="p-4 bg-paper rounded-xl border border-rule">
          <div className="flex items-center gap-2 text-ink font-semibold mb-1">
            <ShieldCheck className="w-4 h-4 text-verdigris" />
            <span>Zero Laboratory Silos</span>
          </div>
          <p className="text-muted leading-relaxed">
            Data belongs to the patient, not hospital IT systems. Works across Dr. Lal PathLabs, Apollo Diagnostics, Max Labs, and City Diagnostics.
          </p>
        </div>
      </div>
    </section>
  );
}
