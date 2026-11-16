'use client';

import React from 'react';
import Link from 'next/link';
import { ArrowRight, ShieldCheck } from 'lucide-react';

export function LandingHeader() {
  return (
    <header className="border-b border-rule bg-surface/90 backdrop-blur-sm sticky top-0 z-30">
      <div className="max-w-5xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between">
        <Link
          href="/"
          className="flex items-center gap-3 group focus-visible:outline-2 focus-visible:outline-verdigris rounded-lg p-1 -m-1"
          aria-label="MediChain AI Home"
        >
          <div className="w-8 h-8 rounded-lg bg-verdigris group-hover:bg-verdigris-hover flex items-center justify-center text-surface font-semibold text-sm transition-colors">
            M
          </div>
          <div>
            <span className="font-semibold text-ink tracking-tight text-base group-hover:text-verdigris transition-colors">
              MediChain
            </span>
            <span className="text-muted text-xs ml-1.5 hidden sm:inline">AI Vault</span>
          </div>
        </Link>

        <nav className="hidden md:flex items-center gap-6 text-sm font-medium text-muted">
          <a href="#proof" className="hover:text-ink transition-colors focus-visible:outline-2 focus-visible:outline-verdigris rounded px-1">
            Live Proof
          </a>
          <a href="#biomarkers" className="hover:text-ink transition-colors focus-visible:outline-2 focus-visible:outline-verdigris rounded px-1">
            Biomarkers
          </a>
          <a href="#privacy" className="hover:text-ink transition-colors focus-visible:outline-2 focus-visible:outline-verdigris rounded px-1">
            Privacy &amp; DPDP
          </a>
          <a href="#clinicians" className="hover:text-ink transition-colors focus-visible:outline-2 focus-visible:outline-verdigris rounded px-1">
            Clinicians
          </a>
        </nav>

        <div className="flex items-center gap-3">
          <Link
            href="/dashboard"
            className="min-h-[40px] px-4 py-2 rounded-lg bg-verdigris text-surface text-xs sm:text-sm font-medium hover:bg-verdigris-hover transition-colors flex items-center gap-1.5 shadow-xs focus-visible:outline-2 focus-visible:outline-verdigris"
          >
            <span>Open Vault</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </Link>
        </div>
      </div>
    </header>
  );
}
