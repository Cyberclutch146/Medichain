import { describe, expect, it, vi } from 'vitest';
import { fireEvent, render, screen } from '@testing-library/react';
import { TrendSheet } from './TrendSheet';
import { axeViolations } from '../../test/axe';
import type { SheetRow } from '../../lib/api';

const rows: SheetRow[] = [
  {
    code: 'hba1c',
    name: 'HbA1c',
    unit: '%',
    count: 2,
    latest: { value: '7.1', status: 'High', referenceRange: '< 7.0', date: '10 Nov 2026', corrected: true, source: { documentId: 'd3', title: 'Follow-up, November', page: 1 } },
    previous: { value: '8.1', status: 'High', referenceRange: '< 7.0', date: '12 Mar 2026', corrected: false, source: { documentId: 'd1', title: 'Diabetes panel, March', page: 2 } },
    change: '−0.7 %',
  },
  {
    code: 'hdl',
    name: 'HDL cholesterol',
    unit: 'mg/dL',
    count: 1,
    latest: { value: '44', status: 'Normal', referenceRange: '> 40', date: '4 Sep 2026', corrected: false, source: { documentId: 'd2', title: 'Diabetes panel, September', page: 1 } },
    previous: null,
    change: null,
  },
];

describe('TrendSheet', () => {
  it('shows each latest value with its flag as text, and the change since the previous one', () => {
    render(<TrendSheet rows={rows} onOpenSource={vi.fn()} />);
    expect(screen.getByText('HbA1c')).toBeTruthy();
    expect(screen.getAllByText('High')[0]).toBeTruthy();
    expect(screen.getByText(/−0.7 % since 12 Mar 2026/)).toBeTruthy();
    expect(screen.getByText(/One result so far/)).toBeTruthy();
  });

  it('marks a value the patient corrected, since its page shows the number as read', () => {
    render(<TrendSheet rows={rows} onOpenSource={vi.fn()} />);
    expect(screen.getAllByText(/Corrected by the patient/)).toHaveLength(1); // the latest HbA1c only
  });

  it('opens the cited report at the cited page', () => {
    const onOpenSource = vi.fn();
    render(<TrendSheet rows={rows} onOpenSource={onOpenSource} />);
    // The spoken name starts with context and ends with the visible text (WCAG 2.5.3).
    fireEvent.click(screen.getByRole('button', { name: 'HbA1c 8.1 %: open Diabetes panel, March, page 2' }));
    expect(onOpenSource).toHaveBeenCalledWith({ documentId: 'd1', title: 'Diabetes panel, March', page: 2 });
  });

  it('marks new values only when some are not new, so the mark means something', () => {
    const { rerender } = render(<TrendSheet rows={[{ ...rows[0], sinceLastVisit: true }, rows[1]]} onOpenSource={vi.fn()} />);
    expect(screen.getAllByText('New since last visit')).toHaveLength(1);
    rerender(<TrendSheet rows={rows.map((r) => ({ ...r, sinceLastVisit: true }))} onOpenSource={vi.fn()} />);
    expect(screen.queryByText('New since last visit')).toBeNull();
  });

  it('cites the report and page without the lab crowding the link', () => {
    const withLab = [{ ...rows[1], latest: { ...rows[1].latest, source: { ...rows[1].latest.source, labName: 'City Diagnostics' } } }];
    render(<TrendSheet rows={withLab} onOpenSource={vi.fn()} />);
    expect(screen.getByRole('button', { name: 'HDL cholesterol 44 mg/dL, City Diagnostics: open Diabetes panel, September, page 1' })).toBeTruthy();
  });

  it('says so when nothing is confirmed yet', () => {
    render(<TrendSheet rows={[]} onOpenSource={vi.fn()} />);
    expect(screen.getByText(/No confirmed values/)).toBeTruthy();
  });

  it('has no axe violations', async () => {
    const { container } = render(<TrendSheet rows={rows} onOpenSource={vi.fn()} />);
    expect(await axeViolations(container)).toEqual([]);
  });
});
