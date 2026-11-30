from dataclasses import dataclass
import math

import numpy as np


class AudioValidationError(ValueError):
    pass


@dataclass(frozen=True)
class AudioMetrics:
    duration: float
    rms_dbfs: float
    peak: float
    clipping_ratio: float


def inspect_audio(
    audio,
    sample_rate: int = 16000,
) -> AudioMetrics:

    samples = np.asarray(
        audio,
        dtype=np.float32,
    )

    if samples.ndim != 1:
        raise AudioValidationError(
            "Invalid audio channel configuration."
        )

    if samples.size == 0:
        raise AudioValidationError(
            "Audio recording is empty."
        )

    if not np.isfinite(samples).all():
        raise AudioValidationError(
            "Audio contains invalid samples."
        )

    duration = samples.size / sample_rate

    if duration < 0.3:
        raise AudioValidationError(
            "Audio recording is too short."
        )

    if duration > 120:
        raise AudioValidationError(
            "Audio exceeds 120 seconds."
        )

    peak = float(np.max(np.abs(samples)))

    rms = float(
        np.sqrt(
            np.mean(
                samples.astype(np.float64) ** 2
            )
        )
    )

    rms_dbfs = 20 * math.log10(
        max(rms, 1e-10)
    )

    clipping_ratio = float(
        np.mean(np.abs(samples) >= 0.99)
    )

    if peak < 0.0001:
        raise AudioValidationError(
            "No audible signal detected. "
            "Check your microphone and record again."
        )

    return AudioMetrics(
        duration=round(duration, 3),
        rms_dbfs=round(rms_dbfs, 2),
        peak=round(peak, 6),
        clipping_ratio=round(clipping_ratio, 6),
    )
