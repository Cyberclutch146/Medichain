'use client';

import React from 'react';
import Link from 'next/link';
import { ShieldCheck, ExternalLink } from 'lucide-react';

export function LandingFooter() {
  return (
    <footer className="border-t border-rule bg-surface/80 py-10 mt-12 text-xs text-muted">
      <div className="max-w-5xl mx-auto px-4 sm:px-6 space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-6 border-b border-rule">
          <div className="flex items-center gap-3">
            <div className="w-7 h-7 rounded-lg bg-verdigris flex items-center justify-center text-surface font-semibold text-xs">
              M
            </div>
            <div>
              <span className="font-semibold text-ink text-sm">MediChain AI</span>
              <p className="text-[11px] text-muted">Provably authentic health records &amp; longitudinal intelligence</p>
            </div>
          </div>

          <div className="flex items-center gap-4 text-xs font-medium">
            <Link href="/dashboard" className="text-ink hover:text-verdigris transition-colors">
              Open Vault
            </Link>
            <a
              href="https://amoy.polygonscan.com/address/0x892a0149182374B09182C0E83210459B98A0A71E"
              target="_blank"
              rel="noopener noreferrer"
              className="hover:text-ink transition-colors flex items-center gap-1"
            >
              <span>Smart Contract</span>
              <ExternalLink className="w-3 h-3" />
            </a>
            <a
              href="https://github.com/Cyberclutch146/Medichain"
              target="_blank"
              rel="noopener noreferrer"
              className="hover:text-ink transition-colors flex items-center gap-1"
            >
              <span>GitHub</span>
              <ExternalLink className="w-3 h-3" />
            </a>
          </div>
        </div>

        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 text-[11px]">
          <p>
            MediChain AI • India DPDP Act 2025/2026 Rule 4 Ready • ABDM M1/M3 Architecture
          </p>
          <div className="flex items-center gap-1.5 text-verdigris font-medium">
            <ShieldCheck className="w-3.5 h-3.5" />
            <span>Zero PHI on Public Ledgers</span>
          </div>
        </div>
      </div>
    </footer>
  );
}
