"""Generate a non-matching stereo 48 kHz test signal (music-like tones, speech-like
modulated noise and sirens). It never produces captions; it only measures the steady
"searching" cost that the backend pays continuously while a game is running.

    uv run python bench/make_synthetic.py out.wav --seconds 90
"""
import argparse

import numpy as np
from scipy.signal import chirp, lfilter
import soundfile as sf


def main():
    p = argparse.ArgumentParser()
    p.add_argument('output')
    p.add_argument('--seconds', type=float, default=90)
    p.add_argument('--rate', type=int, default=48000)
    a = p.parse_args()
    rng = np.random.default_rng(7)
    n = int(a.seconds*a.rate)
    t = np.arange(n)/a.rate
    # pink-ish background
    noise = lfilter([0.049922035, -0.095993537, 0.050612699, -0.004408786],
                    [1, -2.494956002, 2.017265875, -0.522189400], rng.standard_normal(n))
    noise /= np.abs(noise).max()
    # chord progression changing every 2 s
    notes = 220*2**(rng.integers(0, 24, size=int(a.seconds/2)+1)/12)
    music = np.zeros(n)
    for k, f in enumerate(notes):
        s = slice(k*2*a.rate, min(n, (k+1)*2*a.rate))
        for mul in (1, 1.25, 1.5):
            music[s] += np.sin(2*np.pi*f*mul*t[s])
    music /= 3
    # syllable-rate amplitude-modulated band noise (speech-like)
    env = (np.sin(2*np.pi*4*t)+1)/2*(np.sin(2*np.pi*.3*t) > 0)
    speech = lfilter([1, -0.95], [1], rng.standard_normal(n))*env
    speech /= np.abs(speech).max()
    siren = chirp(t % 4, 600, 4, 1400, method='quadratic')*(t % 20 > 12)
    left = .25*noise+.3*music+.35*speech+.15*siren
    right = .25*np.roll(noise, 999)+.3*music+.25*speech+.2*siren
    stereo = np.stack([left, right], 1)
    stereo *= .5/np.abs(stereo).max()
    sf.write(a.output, stereo.astype('float32'), a.rate, subtype='FLOAT')
    print(a.output, stereo.shape)


if __name__ == '__main__':
    main()
