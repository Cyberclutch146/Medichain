import React from 'react';
import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { ClinicQrCard } from './ClinicQrCard';
import { axeViolations } from '../../test/axe';

describe('ClinicQrCard', () => {
  it('renders a clinic desk QR SVG and share code cleanly with zero axe violations', async () => {
    const { container } = render(
      <ClinicQrCard
        profile={{
          user_id: 'doc-1',
          full_name: 'Dr. Meera Rao',
          registration_number: 'KMC-12345',
          council: 'KMC',
          specialty: 'Endocrinology',
          verification_status: 'verified',
          verified_at: '2026-11-28T10:00:00Z',
          share_code: 'DR-RAO001',
        }}
      />
    );
    expect(screen.getByRole('img', { name: /clinic desk qr code for DR-RAO001/i })).toBeTruthy();
    expect(screen.getAllByText('DR-RAO001').length).toBeGreaterThanOrEqual(1);
    expect(await axeViolations(container)).toEqual([]);
  });
});
