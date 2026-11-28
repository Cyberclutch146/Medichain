import React from 'react';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import { DoctorInstructionBox } from './DoctorInstructionBox';
import { axeViolations } from '../../test/axe';

describe('DoctorInstructionBox', () => {
  it('sends written instructions and renders sent notes without axe violations', async () => {
    const onSend = vi.fn().mockResolvedValue(undefined);
    const { container } = render(
      <DoctorInstructionBox
        patientName="Ankit"
        instructions={[
          {
            id: 'inst-1',
            patient_id: 'pat-1',
            doctor_id: 'doc-1',
            doctor_name: 'Dr. Ani Agarwal',
            message: 'Stay hydrated.',
            has_audio: false,
            audio_content_type: null,
            audio_duration_sec: null,
            created_at: '2026-11-29T02:50:00Z',
          },
        ]}
        onSend={onSend}
        loadAudio={vi.fn()}
      />
    );

    expect(await axeViolations(container)).toEqual([]);
    expect(screen.getByText('Stay hydrated.')).toBeTruthy();

    const textarea = screen.getByLabelText(/instruction or review for patient/i);
    fireEvent.change(textarea, { target: { value: 'Repeat HbA1c in 3 months.' } });
    fireEvent.click(screen.getByRole('button', { name: /send to patient/i }));

    await waitFor(() =>
      expect(onSend).toHaveBeenCalledWith({
        message: 'Repeat HbA1c in 3 months.',
        audio: undefined,
        durationSec: undefined,
      })
    );
  });
});
