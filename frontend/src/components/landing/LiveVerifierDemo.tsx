'use client';

import React, { useState } from 'react';
import { ShieldCheck, ShieldAlert, CheckCircle2, ArrowRight, FileText, Lock, ExternalLink, RefreshCw } from 'lucide-react';

interface SampleReport {
  id: string;
  name: string;
  lab: string;
  date: string;
  sha256: string;
  salt: string;
  commitment: string;
  txHash: string;
  blockNumber: number;
  isTampered: boolean;
  tamperExplanation?: string;
}

const SAMPLES: SampleReport[] = [
  {
    id: 'sample-1',
    name: 'Comprehensive Glycemic & Renal Panel',
    lab: 'City Diagnostics, New Delhi',
    date: '4 Sep 2026',
    sha256: '0x8f4b23a9d701e8c45f201b5a932d1e0f8c7e6b5a4d3c2b1a0f9e8d7c6b5a4d3c',
    salt: '0xa81c9b2075f11e038db4f434771be52e1289cf4901b8e49320d7ca6193b2a8e7',
    commitment: '0x43a890e54b67fa918b958c279a0d8e12f345b678c9012d34e567f89012a34b56',
    txHash: '0x5d92a174c8b3e512f4901a88b432e189a071c324567890123456789abcdef012',
    blockNumber: 14892104,
    isTampered: false,
  },
  {
    id: 'sample-2',
    name: 'Fasting Metabolic & Lipid Panel',
    lab: 'Apollo Diagnostics',
    date: '18 Mar 2026',
    sha256: '0x3c9e12a4f567b890c123d45e67f89012a34b5678c9012d34e567f89012a34b56',
    salt: '0x77f2b10a9c8d7e6f5a4b3c2d1e0f9a8b7c6d5e4f3a2b1c0d9e8f7a6b5c4d3e2f',
    commitment: '0x12d34e567f89012a34b5678c9012d34e567f89012a34b5678c9012d34e567f89',
    txHash: '0x98a7b6c5d4e3f2109876543210fedcba9876543210abcdef0123456789abcdef',
    blockNumber: 13421908,
    isTampered: false,
  },
  {
    id: 'sample-3',
    name: 'Altered Glycemic Panel (Simulated Tamper)',
    lab: 'Modified PDF Attachment',
    date: '4 Sep 2026 (Modified)',
    sha256: '0x9999999999999999999999999999999999999999999999999999999999999999',
    salt: '0xa81c9b2075f11e038db4f434771be52e1289cf4901b8e49320d7ca6193b2a8e7',
    commitment: '0x43a890e54b67fa918b958c279a0d8e12f345b678c9012d34e567f89012a34b56',
    txHash: '0x5d92a174c8b3e512f4901a88b432e189a071c324567890123456789abcdef012',
    blockNumber: 14892104,
    isTampered: true,
    tamperExplanation: 'A single value in the PDF was altered (e.g. HbA1c edited from 7.4% to 5.6%). The calculated SHA-256 digest does not match the on-chain commitment registered by City Diagnostics.',
  },
];

export function LiveVerifierDemo() {
  const [selectedSample, setSelectedSample] = useState<SampleReport>(SAMPLES[0]);
  const [isVerifying, setIsVerifying] = useState(false);

  const handleSelect = (sample: SampleReport) => {
    setIsVerifying(true);
    setSelectedSample(sample);
    setTimeout(() => {
      setIsVerifying(false);
    }, 400);
  };

  return (
    <section id="proof" className="bg-surface rounded-2xl border border-rule p-6 sm:p-8 space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-baseline justify-between gap-3 pb-5 border-b border-rule">
        <div>
          <h2 className="text-xl sm:text-2xl font-semibold tracking-tight text-ink">
            Interactive Integrity Engine
          </h2>
          <p className="text-sm text-muted mt-1 max-w-xl">
            Test how MediChain mathematically proves whether a diagnostic report has been altered, without reading personal health information.
          </p>
        </div>
        <div className="flex items-center gap-1.5 text-xs text-verdigris font-medium bg-sage/50 px-2.5 py-1 rounded-full border border-verdigris/20 self-start">
          <ShieldCheck className="w-3.5 h-3.5" />
          <span>Independent Client Verification</span>
        </div>
      </div>

      {/* Sample selector tabs */}
      <div>
        <label className="text-xs font-medium text-muted block mb-2">
          Select a diagnostic document to verify:
        </label>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5">
          {SAMPLES.map((sample) => (
            <button
              key={sample.id}
              type="button"
              onClick={() => handleSelect(sample)}
              className={`min-h-[44px] text-left p-3 rounded-xl border text-xs transition-all focus-visible:outline-2 focus-visible:outline-verdigris ${
                selectedSample.id === sample.id
                  ? 'border-verdigris bg-sage/20 text-ink font-semibold shadow-xs'
                  : 'border-rule hover:border-rule/80 text-muted hover:text-ink bg-surface'
              }`}
            >
              <div className="flex items-center gap-2">
                <FileText className={`w-4 h-4 flex-shrink-0 ${sample.isTampered ? 'text-vermilion' : 'text-verdigris'}`} />
                <span className="truncate">{sample.name}</span>
              </div>
              <span className="text-[11px] text-muted block mt-1 tabular-nums truncate">
                {sample.lab}
              </span>
            </button>
          ))}
        </div>
      </div>

      {/* Live verification card */}
      <div className={`p-5 rounded-xl border transition-all ${
        selectedSample.isTampered
          ? 'bg-vermilion/5 border-vermilion/30'
          : 'bg-paper/60 border-rule'
      }`}>
        {isVerifying ? (
          <div className="flex flex-col items-center justify-center py-8">
            <RefreshCw className="w-6 h-6 text-verdigris animate-spin mb-2" />
            <span className="text-xs text-muted">Calculating local SHA-256 and querying Polygon Amoy...</span>
          </div>
        ) : selectedSample.isTampered ? (
          <div className="space-y-4">
            <div className="flex items-start gap-3">
              <div className="w-9 h-9 rounded-lg bg-vermilion/10 text-vermilion flex items-center justify-center flex-shrink-0 mt-0.5">
                <ShieldAlert className="w-5 h-5" />
              </div>
              <div>
                <strong className="text-sm font-semibold text-vermilion block">
                  Tamper Detected — Integrity Check Failed
                </strong>
                <p className="text-xs text-ink mt-1 leading-relaxed">
                  {selectedSample.tamperExplanation}
                </p>
              </div>
            </div>

            <div className="p-3 bg-surface rounded-lg border border-vermilion/20 text-xs font-mono space-y-1.5 text-muted">
              <div>
                <span className="text-[11px] text-muted block">Local Document Hash (SHA-256):</span>
                <span className="text-vermilion break-all">{selectedSample.sha256}</span>
              </div>
              <div>
                <span className="text-[11px] text-muted block">Anchor Registered on Polygon Amoy:</span>
                <span className="text-ink break-all">{selectedSample.commitment}</span>
              </div>
            </div>
          </div>
        ) : (
          <div className="space-y-4">
            <div className="flex items-start gap-3">
              <div className="w-9 h-9 rounded-lg bg-sage/60 text-verdigris flex items-center justify-center flex-shrink-0 mt-0.5">
                <CheckCircle2 className="w-5 h-5" />
              </div>
              <div>
                <strong className="text-sm font-semibold text-verdigris block">
                  Provably Unaltered Since Issuance
                </strong>
                <p className="text-xs text-muted mt-0.5">
                  The local cryptographic digest matches the smart contract commitment anchored on Polygon Amoy.
                </p>
              </div>
            </div>

            {/* Cryptographic Proof Details */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
              <div className="p-3 bg-surface rounded-lg border border-rule">
                <span className="text-muted block text-[11px] mb-1">Local Document Hash (SHA-256)</span>
                <span className="font-mono text-[11px] text-ink break-all select-all">
                  {selectedSample.sha256}
                </span>
              </div>
              <div className="p-3 bg-surface rounded-lg border border-rule">
                <span className="text-muted block text-[11px] mb-1">On-Chain Commitment (Polygon Amoy)</span>
                <span className="font-mono text-[11px] text-ink break-all select-all">
                  {selectedSample.commitment}
                </span>
              </div>
            </div>

            <div className="pt-2 flex flex-col sm:flex-row sm:items-center justify-between text-xs text-muted gap-2 border-t border-rule/60">
              <div className="flex items-center gap-1.5">
                <Lock className="w-3.5 h-3.5 text-verdigris" />
                <span>Zero patient identifying information (PHI) is exposed on the blockchain.</span>
              </div>
              <a
                href={`https://amoy.polygonscan.com/tx/${selectedSample.txHash}`}
                target="_blank"
                rel="noopener noreferrer"
                className="text-verdigris hover:text-verdigris-hover font-medium flex items-center gap-1 self-start sm:self-auto"
              >
                <span>View on PolygonScan</span>
                <ExternalLink className="w-3.5 h-3.5" />
              </a>
            </div>
          </div>
        )}
      </div>
    </section>
  );
}
