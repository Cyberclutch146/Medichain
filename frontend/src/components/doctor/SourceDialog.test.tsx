import React from 'react';
import { render, screen, waitFor } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import { SourceDialog } from './SourceDialog';
import { axeViolations } from '../../test/axe';

describe('SourceDialog', () => {
  it('renders bbox highlight overlay when source includes bounding box coordinates', async () => {
    globalThis.URL.createObjectURL = vi.fn(() => 'blob:mock-img');
    globalThis.URL.revokeObjectURL = vi.fn();

    const load = vi.fn().mockResolvedValue({ url: 'blob:mock-img', type: 'image/png' });
    const { container } = render(
      <SourceDialog
        source={{ documentId: 'doc-1', title: 'Diabetes panel', page: 2, bbox: [50, 120, 400, 150] }}
        load={load}
        onClose={vi.fn()}
      />
    );

    expect(screen.getByText(/Page 2 · Highlighted source region/)).toBeTruthy();
    const box = await waitFor(() => screen.getByTestId('bbox-highlight'));
    expect(box.style.left).toContain('%');
    expect(await axeViolations(container)).toEqual([]);
  });
});
