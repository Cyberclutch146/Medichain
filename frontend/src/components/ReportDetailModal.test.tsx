import { describe, expect, it, vi } from 'vitest';
import { fireEvent, render, screen } from '@testing-library/react';
import { ReportDetailModal } from './ReportDetailModal';
import { MOCK_REPORTS } from '../data/mockData';
import type { LabReport } from '../types';

const [first, second] = MOCK_REPORTS;
const props = { onClose: vi.fn(), onOpenReceipt: vi.fn(), onShareWithDoctor: vi.fn() };

describe('ReportDetailModal', () => {
  it('opens as a modal dialog', () => {
    render(<ReportDetailModal report={first} isOpen {...props} />);
    expect(screen.getByRole('dialog', { hidden: true })).toHaveProperty('open', true);
  });

  it('starts every report on the summary, even after the document view was open', () => {
    const { rerender } = render(<ReportDetailModal report={first} isOpen {...props} />);
    fireEvent.click(screen.getByRole('button', { name: 'See the original' }));
    expect(screen.getByText('Original document')).toBeTruthy();

    fireEvent.click(screen.getByRole('button', { name: 'Close report' })); // fires `close`
    rerender(<ReportDetailModal report={null} isOpen={false} {...props} />);
    rerender(<ReportDetailModal report={second} isOpen {...props} />);
    expect(screen.queryByText('Original document')).toBeNull();
    expect(screen.getByText('Results')).toBeTruthy();
  });

  it('hides the receipt link and explains missing values for an unverified upload', () => {
    const upload: LabReport = { ...first, id: 'rep-x', verifiedAuthentic: false, keyBiomarkers: [], receipt: undefined };
    render(<ReportDetailModal report={upload} isOpen {...props} />);
    expect(screen.queryByRole('button', { name: /receipt/i })).toBeNull();
    expect(screen.getByText('Not yet verified')).toBeTruthy();
    expect(screen.getByText(/No values yet/)).toBeTruthy();
  });

  it('shows why sharing was refused, with a way to fix it', () => {
    const onManageConsent = vi.fn();
    render(<ReportDetailModal report={first} isOpen {...props} notice="Sharing is paused." onManageConsent={onManageConsent} />);
    expect(screen.getByRole('alert').textContent).toContain('Sharing is paused.');
    fireEvent.click(screen.getByRole('button', { name: 'Manage access' }));
    expect(onManageConsent).toHaveBeenCalled();
  });
});
