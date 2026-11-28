import React from 'react';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import { CaregiverCard } from './CaregiverCard';
import { axeViolations } from '../test/axe';

describe('CaregiverCard', () => {
  it('switches patient context, invites caregivers, and adds dependants', async () => {
    const user = userEvent.setup();
    const onSelectPatient = vi.fn();
    const onInviteCaregiver = vi.fn().mockResolvedValue(undefined);
    const onAcceptInvite = vi.fn().mockResolvedValue(undefined);
    const onRevokeRelationship = vi.fn().mockResolvedValue(undefined);
    const onCreateDependant = vi.fn().mockResolvedValue(undefined);

    const { container } = render(
      <CaregiverCard
        summary={{
          as_patient: [],
          as_caregiver: [
            {
              id: 'rel-1',
              patient_id: 'dep-1',
              patient_name: 'Sita Sharma',
              caregiver_id: 'me',
              caregiver_name: 'Rahul',
              caregiver_phone: null,
              scope: 'manage',
              status: 'active',
              has_login: false,
              accepted_at: '2026-11-28T10:00:00Z',
              revoked_at: null,
            },
          ],
          incoming_invites: [],
        }}
        activePatientId={null}
        onSelectPatient={onSelectPatient}
        onInviteCaregiver={onInviteCaregiver}
        onAcceptInvite={onAcceptInvite}
        onRevokeRelationship={onRevokeRelationship}
        onCreateDependant={onCreateDependant}
      />
    );
    expect(await axeViolations(container)).toEqual([]);

    await user.click(screen.getByRole('button', { name: /Sita Sharma/i }));
    expect(onSelectPatient).toHaveBeenCalledWith('dep-1');

    await user.type(screen.getByLabelText(/caregiver’s mobile number/i), '+919800000002');
    await user.click(screen.getByRole('button', { name: /send invite/i }));
    await waitFor(() => expect(onInviteCaregiver).toHaveBeenCalledWith('+919800000002', 'manage'));

    await user.type(screen.getByLabelText(/full name/i), 'Aarav Sharma');
    await user.click(screen.getByRole('button', { name: /add dependant/i }));
    await waitFor(() => expect(onCreateDependant).toHaveBeenCalledWith({ full_name: 'Aarav Sharma', sex_at_birth: 'female' }));
  });
});
