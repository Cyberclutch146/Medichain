import { describe, expect, it } from 'vitest';
import { render, screen } from '@testing-library/react';
import { ReportList } from './ReportList';
import { MOCK_REPORTS } from '../data/mockData';
import type { LabReport } from '../types';
import { axeViolations } from '../test/axe';

const upload: LabReport = {
  id: 'rep-new',
  title: 'panel',
  date: '2026-11-19',
  displayDate: 'Today',
  labName: 'Lab not identified yet',
  summary: '',
  verifiedAuthentic: false,
  keyBiomarkers: [],
};

describe('ReportList', () => {
  it('shows the verified badge only for verified reports', () => {
    render(<ReportList reports={[upload, MOCK_REPORTS[0]]} onSelectReport={() => {}} />);
    expect(screen.getAllByText('Sealed')).toHaveLength(1);
    expect(screen.getAllByText('Not yet verified')).toHaveLength(1);
  });

  it('counts filtered results against the stored total', () => {
    render(<ReportList reports={MOCK_REPORTS.slice(0, 2)} total={3} query="panel" onSelectReport={() => {}} />);
    expect(screen.getByText('2 of 3 reports')).toBeTruthy();
  });

  it('shows an empty state with a way out when nothing matches', () => {
    render(<ReportList reports={[]} total={3} query="xyz" onClearSearch={() => {}} onSelectReport={() => {}} />);
    expect(screen.getByText('No reports match “xyz”.')).toBeTruthy();
    expect(screen.getByRole('button', { name: 'Clear search' })).toBeTruthy();
    expect(screen.queryByText(/0 reports stored/)).toBeNull();
  });

  it('has no axe violations', async () => {
    const { container } = render(<ReportList reports={MOCK_REPORTS} onSelectReport={() => {}} />);
    expect(await axeViolations(container)).toEqual([]);
  });
});
