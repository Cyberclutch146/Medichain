import { describe, expect, it, vi } from 'vitest';
import { fireEvent, render, screen } from '@testing-library/react';
import { ReviewValues } from './ReviewValues';
import { axeViolations } from '../test/axe';
import type { ReviewItem } from '../types';

const misread: ReviewItem = {
  id: 'o1',
  name: 'HbA1c',
  value: '71',
  unit: '%',
  expectedUnit: '%',
  referenceRange: '< 7',
  needsReview: true,
  reason: 'Not a plausible value for this test; check the decimal point',
  corrected: false,
};
const fine: ReviewItem = { ...misread, id: 'o2', name: 'Fasting glucose', value: '129', unit: 'mg/dL', expectedUnit: 'mg/dL', referenceRange: '70 – 99', needsReview: false, reason: null };

describe('ReviewValues', () => {
  it('opens a correction field on a value that needs checking and says why', () => {
    render(<ReviewValues items={[misread, fine]} onCorrect={vi.fn()} />);
    expect(screen.getByText(/check the decimal point/)).toBeTruthy();
    expect(screen.getByLabelText('Correct HbA1c, in %')).toBeTruthy();
    expect(screen.queryByLabelText(/Correct Fasting glucose/)).toBeNull(); // the others stay closed
    fireEvent.click(screen.getByRole('button', { name: 'Fix this value for Fasting glucose' })); // contains the visible text
    expect(screen.getByLabelText('Correct Fasting glucose, in mg/dL')).toBeTruthy();
  });

  it('sends a number, and refuses anything else before calling the API', async () => {
    const onCorrect = vi.fn().mockResolvedValue(undefined);
    render(<ReviewValues items={[misread]} onCorrect={onCorrect} />);
    const field = screen.getByLabelText('Correct HbA1c, in %');
    fireEvent.change(field, { target: { value: 'seven' } });
    fireEvent.click(screen.getByRole('button', { name: 'Save HbA1c' }));
    expect((await screen.findByRole('alert')).textContent).toMatch(/number/);
    expect(onCorrect).not.toHaveBeenCalled();

    fireEvent.change(field, { target: { value: '7.1' } });
    fireEvent.click(screen.getByRole('button', { name: 'Save HbA1c' }));
    await vi.waitFor(() => expect(onCorrect).toHaveBeenCalledWith(misread, 7.1));
  });

  it("shows the API's reason when a correction is refused", async () => {
    render(<ReviewValues items={[misread]} onCorrect={() => Promise.reject(new Error('Not a plausible value for this test; check the decimal point'))} />);
    fireEvent.change(screen.getByLabelText('Correct HbA1c, in %'), { target: { value: '71' } });
    fireEvent.click(screen.getByRole('button', { name: 'Save HbA1c' }));
    expect((await screen.findByRole('alert')).textContent).toContain('plausible');
  });

  it('explains a file with no values', () => {
    render(<ReviewValues items={[]} onCorrect={vi.fn()} />);
    expect(screen.getByText(/No values could be read/)).toBeTruthy();
  });

  it('has no axe violations', async () => {
    const { container } = render(<ReviewValues items={[misread, fine]} onCorrect={vi.fn()} />);
    expect(await axeViolations(container)).toEqual([]);
  });
});
