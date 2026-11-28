import React from 'react';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import { DoctorApplicationCard } from './DoctorApplicationCard';
import { axeViolations } from '../test/axe';

describe('DoctorApplicationCard', () => {
  it('validates fields, submits application, and shows pending share code', async () => {
    const user = userEvent.setup();
    const onSubmit = vi.fn().mockResolvedValue({
      user_id: 'd1',
      full_name: 'Dr. Kavita Nair',
      registration_number: 'KMC-90812',
      council: 'Karnataka Medical Council',
      specialty: 'Endocrinology',
      verification_status: 'pending',
      verified_at: null,
      share_code: 'DR-ABC123',
    });

    const { container } = render(<DoctorApplicationCard onSubmit={onSubmit} />);
    expect(await axeViolations(container)).toEqual([]);

    await user.click(screen.getByRole('button', { name: /submit for verification/i }));
    expect(screen.getByRole('alert').textContent).toMatch(/registration number/i);

    await user.type(screen.getByLabelText(/full name/i), 'Dr. Kavita Nair');
    await user.type(screen.getByLabelText(/registration number/i), 'KMC-90812');
    await user.clear(screen.getByLabelText(/medical council/i));
    await user.type(screen.getByLabelText(/medical council/i), 'Karnataka Medical Council');
    await user.type(screen.getByLabelText(/specialty/i), 'Endocrinology');
    await user.click(screen.getByRole('button', { name: /submit for verification/i }));

    await waitFor(() => {
      expect(screen.getByText(/verification pending/i)).toBeTruthy();
      expect(screen.getByText('DR-ABC123')).toBeTruthy();
    });
  });
});
