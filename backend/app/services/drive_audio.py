"""Prepare paired audio from the same source clip, without retaining microphone audio."""
import hashlib
import io
import math
import wave

import numpy as np
from scipy.signal import resample_poly

RATE = 16000
MAX_BYTES = 6 * 1024 * 1024


def decode(raw):
    """Accept bounded uncompressed, mono or stereo PCM16 WAV. Reject truncated data."""
    try:
        with wave.open(io.BytesIO(raw), "rb") as f:
            channels, rate, width, count = f.getnchannels(), f.getframerate(), f.getsampwidth(), f.getnframes()
            if channels not in (1, 2) or width != 2 or not 8000 <= rate <= 48000 or not rate // 4 <= count <= 25*rate:
                raise ValueError
            samples = np.frombuffer(f.readframes(count), dtype="<i2").reshape(count, channels).mean(axis=1)
    except (ValueError, EOFError, wave.Error, OverflowError) as exc:
        raise ValueError("Choose a 0.25–25 second 16-bit PCM WAV, mono or stereo, 8–48 kHz.") from exc
    if rate != RATE:
        factor = math.gcd(rate, RATE)
        samples = resample_poly(samples, RATE // factor, rate // factor)
    if np.mean(samples ** 2) < 1:
        raise ValueError("The audio is silent. Choose a different clip.")
    return samples


def pcm(samples):
    out = io.BytesIO()
    with wave.open(out, "wb") as f:
        f.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        f.writeframes(np.rint(samples).clip(-32767, 32767).astype("<i2").tobytes())
    return out.getvalue()


def variants(raw, background, snr):
    voice = decode(raw)
    if background is None:
        noise = np.random.default_rng(42).standard_normal(len(voice))
    else:
        noise = np.resize(decode(background), len(voice))
    signal_power = float(np.mean(voice ** 2))
    noise_power = float(np.mean(noise ** 2))
    if not noise_power:
        raise ValueError("The selected section of background audio is silent.")
    multiplier = math.sqrt(signal_power / (noise_power * 10 ** (snr / 10)))
    mixed = voice + multiplier * noise
    # One common gain prevents clipping while preserving the specified ratio.
    gain = min(1.0, 32767 / max(float(abs(voice).max()), float(abs(mixed).max())))
    details = dict(snr_db=snr, rate_hz=RATE, seconds=round(len(voice)/RATE, 3),
                   audio_sha256=hashlib.sha256(raw).hexdigest(),
                   noise="uploaded" if background else "gaussian",
                   noise_sha256=hashlib.sha256(background).hexdigest() if background else None,
                   noise_seed=None if background else 42, gain=gain)
    return pcm(voice * gain), pcm(mixed * gain), details
