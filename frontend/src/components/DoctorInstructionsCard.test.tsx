import React from 'react';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import { DoctorInstructionsCard } from './DoctorInstructionsCard';
import { axeViolations } from '../test/axe';

describe('DoctorInstructionsCard', () => {
  it('displays doctor notes, streams voice audio on click, and passes axe', async () => {
    const loadAudio = vi.fn().mockResolvedValue({ url: 'blob:voice-1', type: 'audio/webm' });
    const { container } = render(
      <DoctorInstructionsCard
        instructions={[
          {
            id: 'inst-1',
            patient_id: 'pat-1',
            doctor_id: 'doc-1',
            doctor_name: 'Dr. Ani Agarwal',
            message: 'Take medication after breakfast and repeat KFT in 4 weeks.',
            has_audio: true,
            audio_content_type: 'audio/webm',
            audio_duration_sec: 6,
            created_at: '2026-11-29T02:50:00Z',
          },
        ]}
        loadAudio={loadAudio}
      />
    );

    expect(await axeViolations(container)).toEqual([]);
    expect(screen.getByText('Dr. Ani Agarwal')).toBeTruthy();
    expect(screen.getByText(/repeat KFT in 4 weeks/i)).toBeTruthy();

    fireEvent.click(screen.getByRole('button', { name: /listen to voice note \(6s\)/i }));
    await waitFor(() => expect(loadAudio).toHaveBeenCalledWith('inst-1'));
    expect(document.querySelector('audio[src="blob:voice-1"]')).toBeTruthy();
  });
});
