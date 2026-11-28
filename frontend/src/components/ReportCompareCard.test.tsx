import React from 'react';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import { ReportCompareCard } from './ReportCompareCard';
import { axeViolations } from '../test/axe';

describe('ReportCompareCard', () => {
  it('compares two sealed reports side-by-side and shows same-lab comparability with zero axe violations', async () => {
    const user = userEvent.setup();
    const onCompare = vi.fn().mockResolvedValue({
      a: 'doc-1',
      b: 'doc-2',
      same_lab: false,
      rows: [
        {
          analyte_code: 'hba1c',
          unit: '%',
          a_value: 7.8,
          b_value: 7.4,
          a_flag: 'high',
          b_flag: 'high',
          delta: -0.4,
          direction: 'down',
        },
      ],
      only_in_a: ['cholesterol_total'],
      only_in_b: [],
    });

    const { container } = render(
      <ReportCompareCard
        reports={[
          { id: 'doc-2', title: 'September panel', displayDate: '4 Sep 2026' },
          { id: 'doc-1', title: 'March panel', displayDate: '12 Mar 2026' },
        ]}
        onCompare={onCompare}
      />
    );
    expect(await axeViolations(container)).toEqual([]);

    await user.click(screen.getByRole('button', { name: /compare reports/i }));
    await waitFor(() => expect(onCompare).toHaveBeenCalledWith('doc-1', 'doc-2'));
    expect(screen.getByText(/Reports are from different labs/i)).toBeTruthy();
    expect(screen.getByText('HbA1c')).toBeTruthy();
    expect(screen.getByText('-0.4')).toBeTruthy();
    expect(screen.getByText(/Only in earlier: Total cholesterol/i)).toBeTruthy();
    expect(await axeViolations(container)).toEqual([]);
  });
});
