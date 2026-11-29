import React from 'react';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import { DoctorAccessCard } from './DoctorAccessCard';
import { INITIAL_DOCTOR_ACCESS } from '../data/mockData';
import { axeViolations } from '../test/axe';

describe('DoctorAccessCard', () => {
  it('drains the access bar against the grant length, not a fixed week', () => {
    const bar = (days: number, grantDays?: number) => {
      const { container, unmount } = render(
        <DoctorAccessCard access={{ ...INITIAL_DOCTOR_ACCESS, active: true, daysRemaining: days, grantDays }} onRevokeAccess={vi.fn()} onGrantAccess={vi.fn()} />
      );
      const scale = (container.querySelector('[style*="scaleX"]') as HTMLElement).style.transform;
      unmount();
      return scale;
    };
    expect(bar(15, 30)).toBe('scaleX(0.5)');
    expect(bar(30, 30)).toBe('scaleX(1)');
    expect(bar(15)).toBe('scaleX(1)'); // grant length unknown: never shows more used than is known
  });

  it('finds a verified doctor by share code and supports invite by phone without UUIDs', async () => {
    const user = userEvent.setup();
    const onLookupDoctor = vi.fn().mockResolvedValue({
      user_id: 'doc-uuid-hidden',
      full_name: 'Dr. Arvind Kulkarni',
      registration_number: 'MMC-44901',
      council: 'Maharashtra Medical Council',
      specialty: 'Cardiology',
      verification_status: 'verified',
      verified_at: '2026-11-28T10:00:00Z',
      share_code: 'DR-KULK99',
    });
    const onShareByCode = vi.fn().mockResolvedValue(undefined);
    const onInviteByPhone = vi.fn().mockResolvedValue(undefined);

    const { container } = render(
      <DoctorAccessCard
        access={INITIAL_DOCTOR_ACCESS}
        onRevokeAccess={vi.fn()}
        onGrantAccess={vi.fn()}
        onLookupDoctor={onLookupDoctor}
        onShareByCode={onShareByCode}
        onInviteByPhone={onInviteByPhone}
      />
    );
    expect(await axeViolations(container)).toEqual([]);

    await user.type(screen.getByLabelText(/share code or registration number/i), 'DR-KULK99');
    await user.click(screen.getByRole('button', { name: /find doctor/i }));

    await waitFor(() => expect(screen.getByText('Dr. Arvind Kulkarni')).toBeTruthy());
    expect(screen.queryByText('doc-uuid-hidden')).toBeNull();

    const shareButtons = screen.getAllByRole('button', { name: /share for 7 days/i });
    await user.click(shareButtons[shareButtons.length - 1]);
    await waitFor(() => expect(onShareByCode).toHaveBeenCalledWith('DR-KULK99'));

    await user.click(screen.getByRole('button', { name: /invite by phone instead/i }));
    await user.type(screen.getByLabelText(/doctor’s mobile number/i), '+919820011223');
    await user.click(screen.getByRole('button', { name: /send invite/i }));
    await waitFor(() => expect(onInviteByPhone).toHaveBeenCalledWith('+919820011223'));
  });

  it('supports 2-tap clinic desk QR flow with last 6 months preset, duration, and purpose', async () => {
    const user = userEvent.setup();
    const onLookupDoctor = vi.fn().mockResolvedValue({
      user_id: 'doc-uuid-hidden',
      full_name: 'Dr. Arvind Kulkarni',
      registration_number: 'MMC-44901',
      council: 'Maharashtra Medical Council',
      specialty: 'Cardiology',
      verification_status: 'verified',
      verified_at: '2026-11-28T10:00:00Z',
      share_code: 'DR-KULK99',
    });
    const onShareWithOptions = vi.fn().mockResolvedValue(undefined);

    const { container } = render(
      <DoctorAccessCard
        access={INITIAL_DOCTOR_ACCESS}
        onRevokeAccess={vi.fn()}
        onGrantAccess={vi.fn()}
        onLookupDoctor={onLookupDoctor}
        onShareWithOptions={onShareWithOptions}
        initialShareCode="DR-KULK99"
      />
    );

    await waitFor(() => expect(onLookupDoctor).toHaveBeenCalledWith('DR-KULK99'));
    await waitFor(() => expect(screen.getByText('Dr. Arvind Kulkarni')).toBeTruthy());

    await user.click(screen.getByRole('button', { name: /last 6 months/i }));
    await user.click(screen.getByRole('button', { name: /1 day/i }));
    const purposeInput = screen.getByLabelText(/purpose/i);
    await user.clear(purposeInput);
    await user.type(purposeInput, 'Diabetic follow-up');

    await user.click(screen.getByRole('button', { name: /share for 1 day/i }));
    await waitFor(() =>
      expect(onShareWithOptions).toHaveBeenCalledWith({
        shareCode: 'DR-KULK99',
        days: 1,
        sinceMonths: 6,
        purpose: 'Diabetic follow-up',
      })
    );
    expect(await axeViolations(container)).toEqual([]);
  });
});
