import { describe, expect, it } from 'vitest';
import { fireEvent, render, screen } from '@testing-library/react';
import { HeroTrajectory } from './HeroTrajectory';
import { HBA1C_TRAJECTORY } from '../data/mockData';
import { axeViolations } from '../test/axe';

describe('HeroTrajectory', () => {
  it('names the span of the trend from the data', () => {
    render(<HeroTrajectory points={HBA1C_TRAJECTORY} />);
    expect(screen.getByRole('heading', { name: 'HbA1c since Oct 2025' })).toBeTruthy();
  });

  it('renders one pressable button per result and updates the readout', () => {
    const { container } = render(<HeroTrajectory points={HBA1C_TRAJECTORY} />);
    const buttons = screen.getAllByRole('button');
    expect(buttons).toHaveLength(HBA1C_TRAJECTORY.length);
    expect(buttons[2].getAttribute('aria-pressed')).toBe('true');

    fireEvent.click(buttons[0]);
    expect(buttons[0].getAttribute('aria-pressed')).toBe('true');
    expect(buttons[2].getAttribute('aria-pressed')).toBe('false');
    const readout = container.querySelector('[aria-live]')!.textContent!;
    expect(readout).toContain('8.6');
    expect(readout).toContain('Dr. Lal PathLabs');
  });

  it('renders an empty state with no results', () => {
    render(<HeroTrajectory points={[]} />);
    expect(screen.getByText(/appears here once a report/)).toBeTruthy();
  });

  it('has no axe violations', async () => {
    const { container } = render(<HeroTrajectory points={HBA1C_TRAJECTORY} />);
    expect(await axeViolations(container)).toEqual([]);
  });

  it('shows the RCV significance headline and personal baseline when provided', () => {
    render(
      <HeroTrajectory
        points={HBA1C_TRAJECTORY}
        significance={{
          analyte: 'hba1c',
          pct_change: -8.6,
          verdict: 'exceeds_rcv_down',
          comparability: { same_unit: true, same_lab: false },
          text: 'This change is bigger than normal day-to-day variation.',
          rcv: { method: 'symmetric', z: 1.96, up: 4.0, down: -4.0, cv_a: 0.8, cv_i: 1.2, cv_i_source: 'EFLM' },
          personal_baseline: { count: 3, median: 7.4, spread: 0.5, band_low: 6.15, band_high: 8.65, outside_usual_band: false },
        }}
      />
    );
    expect(screen.getByText(/bigger than normal day-to-day variation/i)).toBeTruthy();
    expect(screen.getByText(/Different labs/)).toBeTruthy();
    expect(screen.getByText(/Usual band 6.15–8.65%/)).toBeTruthy();
  });
});
