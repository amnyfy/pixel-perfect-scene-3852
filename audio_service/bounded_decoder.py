import av
import numpy as np


class AudioDurationExceeded(ValueError):
    pass


def decode_bounded(
    path,
    sample_rate=16000,
    max_duration=120,
):
    if sample_rate <= 0 or max_duration <= 0:
        raise ValueError("Invalid decoding limits.")

    max_samples = int(sample_rate * max_duration)

    output = np.empty(max_samples, dtype=np.float32)
    total = 0

    resampler = av.AudioResampler(
        format="s16",
        layout="mono",
        rate=sample_rate,
    )

    def consume(frames):
        nonlocal total

        for frame in frames:
            if total + frame.samples > max_samples:
                raise AudioDurationExceeded(
                    f"Audio exceeds {max_duration} seconds."
                )

            samples = frame.to_ndarray().reshape(-1)

            end = total + samples.size

            if end > max_samples:
                raise AudioDurationExceeded(
                    f"Audio exceeds {max_duration} seconds."
                )

            output[total:end] = (
                samples.astype(np.float32) / 32768.0
            )

            total = end

    with av.open(str(path), mode="r") as container:
        if not container.streams.audio:
            raise ValueError("No audio stream found.")

        for frame in container.decode(audio=0):
            consume(resampler.resample(frame))

        consume(resampler.resample(None))

    return output[:total].copy()
