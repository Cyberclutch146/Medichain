import React from 'react';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import { OnboardingCard } from './OnboardingCard';
import { axeViolations } from '../test/axe';

describe('OnboardingCard', () => {
  it('validates missing name or DOB and submits profile values', async () => {
    const user = userEvent.setup();
    const onSubmit = vi.fn().mockResolvedValue(undefined);
    const { container } = render(<OnboardingCard onSubmit={onSubmit} />);

    expect(await axeViolations(container)).toEqual([]);

    await user.click(screen.getByRole('button', { name: /save and continue/i }));
    expect(screen.getByRole('alert').textContent).toMatch(/full name/i);
    expect(onSubmit).not.toHaveBeenCalled();

    await user.type(screen.getByLabelText(/full name/i), 'Asha Sharma');
    await user.type(screen.getByLabelText(/date of birth/i), '1982-04-15');
    await user.selectOptions(screen.getByLabelText(/sex at birth/i), 'female');
    await user.selectOptions(screen.getByLabelText(/preferred language/i), 'hi');
    await user.click(screen.getByRole('button', { name: /save and continue/i }));

    await waitFor(() =>
      expect(onSubmit).toHaveBeenCalledWith({
        full_name: 'Asha Sharma',
        date_of_birth: '1982-04-15',
        sex_at_birth: 'female',
        preferred_language: 'hi',
      })
    );
  });
});
