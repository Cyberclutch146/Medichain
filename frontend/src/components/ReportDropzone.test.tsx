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
    const onAddFile = vi.fn();
    render(<ReportDropzone onAddFile={onAddFile} />);
    dropOn([file('setup.exe', 'application/x-msdownload')]);
    expect(screen.getByRole('alert').textContent).toContain('setup.exe');
    expect(onAddFile).not.toHaveBeenCalled();
  });

  it('hands a dropped PDF over and says it is sealed only when it was', async () => {
    const onAddFile = vi.fn().mockResolvedValue(true);
    render(<ReportDropzone onAddFile={onAddFile} />);
    dropOn([file('panel.pdf', 'application/pdf')]);
    expect(onAddFile).toHaveBeenCalledTimes(1);
    expect(onAddFile.mock.calls[0][0].name).toBe('panel.pdf');
    expect(await screen.findByText(/is sealed and saved/i)).toBeTruthy();
  });

  it('does not call an unsealed upload verified', async () => {
    render(<ReportDropzone onAddFile={vi.fn().mockResolvedValue(false)} />);
    dropOn([file('panel.pdf', 'application/pdf')]);
    expect(await screen.findByText(/is saved\. Check its values/i)).toBeTruthy();
    expect(screen.queryByText(/verified/i)).toBeNull();
  });

  it('shows why an upload failed', async () => {
    render(<ReportDropzone onAddFile={() => Promise.reject(new Error('The file is larger than the upload limit'))} />);
    dropOn([file('panel.pdf', 'application/pdf')]);
    expect((await screen.findByRole('alert')).textContent).toContain('upload limit');
  });

  it('checks size and falls back to the extension when the browser gives no type', () => {
    expect(checkReportFile(file('scan.jpg', ''))).toBeNull();
    expect(checkReportFile(file('big.pdf', 'application/pdf', 16 * 1024 * 1024))).toMatch(/larger than 15 MB/); // the API's limit
  });

  it('has no axe violations (no nested interactive controls)', async () => {
    const { container } = render(<ReportDropzone onAddFile={() => {}} />);
    expect(await axeViolations(container)).toEqual([]);
  });
});
