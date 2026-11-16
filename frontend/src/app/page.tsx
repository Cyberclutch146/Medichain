'use client';

import React from 'react';
import Link from 'next/link';
import { LandingHeader } from '../components/landing/LandingHeader';
import { LiveVerifierDemo } from '../components/landing/LiveVerifierDemo';
import { ProblemSolutionSection } from '../components/landing/ProblemSolutionSection';
import { BiomarkerTrajectoryShowcase } from '../components/landing/BiomarkerTrajectoryShowcase';
import { ArchitectureSection } from '../components/landing/ArchitectureSection';
import { ClinicianSection } from '../components/landing/ClinicianSection';
import { LandingFooter } from '../components/landing/LandingFooter';
import { ArrowRight, ShieldCheck, Lock, Activity, Check } from 'lucide-react';

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-paper flex flex-col text-ink selection:bg-verdigris/20">
      <LandingHeader />

      <main className="flex-1 max-w-5xl w-full mx-auto px-4 sm:px-6 py-10 sm:py-16 space-y-12 sm:space-y-16">
        {/* Hero Section: The Thesis and Offer */}
        <section className="text-center max-w-3xl mx-auto space-y-6 pt-4 sm:pt-8">
          <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-medium bg-sage/60 text-verdigris border border-verdigris/20">
            <ShieldCheck className="w-3.5 h-3.5" />
            <span>Provably Unaltered Diagnostic Records</span>
          </div>

          <h1 className="text-3xl sm:text-5xl font-bold tracking-tight text-ink leading-[1.15]">
            Health records you can provably trust.
          </h1>

          <p className="text-base sm:text-lg text-muted leading-relaxed max-w-2xl mx-auto">
            Paper reports get lost. PDF attachments can be altered. MediChain anchors diagnostic truth to public blockchain commitments—while keeping your health data completely encrypted on your device.
          </p>

          <div className="flex flex-col sm:flex-row items-center justify-center gap-3 pt-2">
            <Link
              href="/dashboard"
              className="w-full sm:w-auto min-h-[44px] px-6 py-3 rounded-xl bg-verdigris text-surface text-sm font-semibold hover:bg-verdigris-hover transition-colors flex items-center justify-center gap-2 shadow-xs focus-visible:outline-2 focus-visible:outline-verdigris"
            >
              <span>Open Patient Vault</span>
              <ArrowRight className="w-4 h-4" />
            </Link>
            <a
              href="#proof"
              className="w-full sm:w-auto min-h-[44px] px-5 py-3 rounded-xl border border-rule text-sm font-medium text-ink hover:bg-surface transition-colors flex items-center justify-center gap-1.5 focus-visible:outline-2 focus-visible:outline-verdigris"
            >
              <span>Test Live Verification</span>
            </a>
          </div>

          <div className="pt-4 flex flex-wrap items-center justify-center gap-x-6 gap-y-2 text-xs text-muted">
            <span className="flex items-center gap-1.5">
              <Check className="w-3.5 h-3.5 text-verdigris" /> Client-Side AES-256-GCM
            </span>
            <span className="flex items-center gap-1.5">
              <Check className="w-3.5 h-3.5 text-verdigris" /> Zero PHI on Public Ledgers
            </span>
            <span className="flex items-center gap-1.5">
              <Check className="w-3.5 h-3.5 text-verdigris" /> India DPDP Act 2025/2026 Ready
            </span>
          </div>
        </section>

        {/* Hero Mechanism: Interactive In-Browser Verifier */}
        <LiveVerifierDemo />

        {/* Section 2: Clinical Problem & Solution Pillars */}
        <ProblemSolutionSection />

        {/* Section 3: Longitudinal Biomarker Showcase */}
        <BiomarkerTrajectoryShowcase />

        {/* Section 4: Security Architecture & DPDP */}
        <ArchitectureSection />

        {/* Section 5: Clinician Perspective */}
        <ClinicianSection />

        {/* Section 6: Final Call to Action */}
        <section className="bg-surface rounded-2xl border border-rule p-8 sm:p-12 text-center space-y-6">
          <div className="max-w-xl mx-auto space-y-3">
            <h2 className="text-2xl sm:text-3xl font-bold tracking-tight text-ink">
              Your health records belong to you.
            </h2>
            <p className="text-sm text-muted leading-relaxed">
              Experience the patient vault with Asha Sharma’s longitudinal diabetes panels, instant cryptographic receipts, and 1-tap clinician revocation.
            </p>
          </div>

          <div className="pt-2 flex justify-center">
            <Link
              href="/dashboard"
              className="min-h-[44px] px-6 py-3 rounded-xl bg-verdigris text-surface text-sm font-semibold hover:bg-verdigris-hover transition-colors inline-flex items-center gap-2 shadow-xs focus-visible:outline-2 focus-visible:outline-verdigris"
            >
              <span>Launch Live Patient Vault</span>
              <ArrowRight className="w-4 h-4" />
            </Link>
          </div>
        </section>
      </main>

      <LandingFooter />
    </div>
  );
}
