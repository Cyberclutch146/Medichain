'use client';

import React from 'react';
import Link from 'next/link';
import { ShieldCheck } from 'lucide-react';

interface HeaderProps {
  currentTab: 'overview' | 'reports' | 'doctor';
  onSelectTab: (tab: 'overview' | 'reports' | 'doctor') => void;
  reportCount: number;
}

export function Header({ currentTab, onSelectTab, reportCount }: HeaderProps) {
  return (
    <header className="border-b border-rule bg-surface/90 backdrop-blur-sm sticky top-0 z-30">
      <div className="max-w-4xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between">
        <Link href="/" className="flex items-center gap-3 group focus-visible:outline-2 focus-visible:outline-verdigris rounded-lg p-1 -m-1">
          <div className="w-8 h-8 rounded-lg bg-verdigris group-hover:bg-verdigris-hover flex items-center justify-center text-surface font-semibold text-sm transition-colors">
            M
          </div>
          <div>
            <span className="font-semibold text-ink tracking-tight text-base group-hover:text-verdigris transition-colors">MediChain</span>
            <span className="text-muted text-xs ml-2 hidden sm:inline">Asha Sharma</span>
          </div>
        </Link>

        <nav className="flex items-center gap-1 sm:gap-2">
          <button
            type="button"
            onClick={() => onSelectTab('overview')}
            className={`min-h-[40px] px-3 py-1.5 rounded-md text-sm font-medium transition-colors focus-visible:outline-2 focus-visible:outline-verdigris ${
              currentTab === 'overview'
                ? 'bg-paper text-ink font-semibold'
                : 'text-muted hover:text-ink'
            }`}
          >
            Overview
          </button>
          <button
            type="button"
            onClick={() => onSelectTab('reports')}
            className={`min-h-[40px] px-3 py-1.5 rounded-md text-sm font-medium transition-colors flex items-center gap-1.5 focus-visible:outline-2 focus-visible:outline-verdigris ${
              currentTab === 'reports'
                ? 'bg-paper text-ink font-semibold'
                : 'text-muted hover:text-ink'
            }`}
          >
            <span>Reports</span>
            <span className="text-xs px-1.5 py-0.5 rounded-full bg-rule text-muted tabular-nums">
              {reportCount}
            </span>
          </button>
          <button
            type="button"
            onClick={() => onSelectTab('doctor')}
            className={`min-h-[40px] px-3 py-1.5 rounded-md text-sm font-medium transition-colors focus-visible:outline-2 focus-visible:outline-verdigris ${
              currentTab === 'doctor'
                ? 'bg-paper text-ink font-semibold'
                : 'text-muted hover:text-ink'
            }`}
          >
            Doctor Access
          </button>
        </nav>

        <div className="hidden md:flex items-center gap-1.5 text-xs text-verdigris font-medium bg-sage/50 px-2.5 py-1 rounded-full border border-verdigris/20">
          <ShieldCheck className="w-3.5 h-3.5" />
          <span>Vault Encrypted</span>
        </div>
      </div>
    </header>
  );
}
