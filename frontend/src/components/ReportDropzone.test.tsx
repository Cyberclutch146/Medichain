import { describe, expect, it, vi } from 'vitest';
import { fireEvent, render, screen } from '@testing-library/react';
import { ReportDropzone, checkReportFile } from './ReportDropzone';
import { axeViolations } from '../test/axe';

const file = (name: string, type: string, size = 1024) => new File([new Uint8Array(size)], name, { type });

function dropOn(files: File[]) {
  const zone = screen.getByRole('region', { name: 'Add a report' });
  fireEvent.drop(zone, { dataTransfer: { files } });
}

describe('ReportDropzone', () => {
  it('rejects a dropped non-report file and adds nothing', () => {
    const onReportAdded = vi.fn();
    render(<ReportDropzone onReportAdded={onReportAdded} />);
    dropOn([file('setup.exe', 'application/x-msdownload')]);
    expect(screen.getByRole('alert').textContent).toContain('setup.exe');
    expect(onReportAdded).not.toHaveBeenCalled();
  });

  it('adds a dropped PDF as unverified, with no receipt and no values', () => {
    const onReportAdded = vi.fn();
    render(<ReportDropzone onReportAdded={onReportAdded} />);
    dropOn([file('panel.pdf', 'application/pdf')]);
    expect(onReportAdded).toHaveBeenCalledTimes(1);
    const report = onReportAdded.mock.calls[0][0];
    expect(report).toMatchObject({ title: 'panel', verifiedAuthentic: false, keyBiomarkers: [] });
    expect(report.receipt).toBeUndefined();
    expect(screen.getByText(/not verified yet/)).toBeTruthy();
  });

  it('checks size and falls back to the extension when the browser gives no type', () => {
    expect(checkReportFile(file('scan.jpg', ''))).toBeNull();
    expect(checkReportFile(file('huge.pdf', 'application/pdf', 21 * 1024 * 1024))).toMatch(/larger than 20 MB/);
  });

  it('has no axe violations (no nested interactive controls)', async () => {
    const { container } = render(<ReportDropzone onReportAdded={() => {}} />);
    expect(await axeViolations(container)).toEqual([]);
  });
});
