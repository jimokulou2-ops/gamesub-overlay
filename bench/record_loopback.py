"""Record what the speakers play (WASAPI loopback) to a WAV file, for replay benchmarks.

    uv run python bench/record_loopback.py --list
    uv run python bench/record_loopback.py out.wav --seconds 300 [--device N]

Without --device the loopback of the default output device is used. The file keeps the
device's native rate and channel count (the replay harness accepts mono or stereo, so
multichannel output is downmixed to stereo before writing).
"""
import argparse
import sys
import time

import numpy as np
import pyaudiowpatch as pyaudio
import soundfile as sf


def loopbacks(pa):
    return [d for d in pa.get_loopback_device_info_generator()]


def main():
    p = argparse.ArgumentParser()
    p.add_argument('output', nargs='?')
    p.add_argument('--seconds', type=float, default=300)
    p.add_argument('--device', type=int, help='loopback device index from --list')
    p.add_argument('--list', action='store_true')
    a = p.parse_args()
    pa = pyaudio.PyAudio()
    try:
        if a.list or not a.output:
            for d in loopbacks(pa):
                print(d['index'], d['name'], int(d['defaultSampleRate']), 'Hz', d['maxInputChannels'], 'ch')
            return 0
        if a.device is None:
            info = pa.get_default_wasapi_loopback()
        else:
            info = pa.get_device_info_by_index(a.device)
        rate, channels = int(info['defaultSampleRate']), int(info['maxInputChannels'])
        print(f"录制：{info['name']}  {rate} Hz  {channels} 声道  {a.seconds:.0f} 秒 → {a.output}", flush=True)
        with sf.SoundFile(a.output, 'w', rate, min(channels, 2), subtype='FLOAT') as out:
            def callback(data, frames, time_info, status):
                block = np.frombuffer(data, dtype='<f4').reshape(-1, channels)
                if channels > 2:
                    # FL, FR, FC, LFE, BL, BR, SL, SR -> stereo (ITU-style)
                    left = block[:, 0] + .707*block[:, 2] + .707*block[:, 4::2].sum(1)
                    right = block[:, 1] + .707*block[:, 2] + .707*block[:, 5::2].sum(1)
                    block = np.stack([left, right], 1)*.5
                out.write(block)
                return (None, pyaudio.paContinue)
            stream = pa.open(format=pyaudio.paFloat32, channels=channels, rate=rate, input=True,
                             input_device_index=info['index'], frames_per_buffer=rate//100,
                             stream_callback=callback)
            start = time.monotonic()
            try:
                while time.monotonic()-start < a.seconds:
                    time.sleep(1)
                    print(f'\r{time.monotonic()-start:6.0f} s', end='', flush=True)
            except KeyboardInterrupt:
                pass
            stream.stop_stream()
            stream.close()
        print('\n完成', flush=True)
    finally:
        pa.terminate()
    return 0


if __name__ == '__main__':
    sys.exit(main())
