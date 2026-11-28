import React from 'react';
import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { TrustBadge } from './TrustBadge';
import { axeViolations } from '../test/axe';

describe('TrustBadge', () => {
  it('renders plain-language trust ladder states with icons and passes axe', async () => {
    const { container, rerender } = render(<TrustBadge trustState="lab_signed" verifiedAuthentic={true} />);
    expect(screen.getByText('Issued by lab (signature verified)')).toBeTruthy();
    expect(await axeViolations(container)).toEqual([]);

    rerender(<TrustBadge trustState="unchanged_since_upload" verifiedAuthentic={true} />);
    expect(screen.getByText('Unchanged since you added it')).toBeTruthy();

    rerender(<TrustBadge trustState="signs_of_editing" verifiedAuthentic={false} />);
    expect(screen.getByText('Signs of editing found')).toBeTruthy();

    rerender(<TrustBadge trustState="pending" verifiedAuthentic={false} />);
    expect(screen.getByText('Not yet verified')).toBeTruthy();
  });
});
