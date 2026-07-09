"""Sliding-window segmentation for a continuous CSI stream.

The UT-HAR dataset we download is already pre-windowed (250 timesteps per
sample) by its source, so this isn't applied to it — see pipeline.py. It's
needed for the live/replay inference path (api-contract.md's POST
/stream/start), where the backend receives a continuous stream and has to
cut it into model-input-sized windows itself (#25/#29).
"""
import numpy as np


def sliding_window(x: np.ndarray, win_len: int, step: int) -> np.ndarray:
    """Cut a continuous (timesteps, channels) stream into overlapping windows.

    Returns an array of shape (n_windows, win_len, channels). The final
    partial window (if the stream length isn't an exact fit) is dropped.
    """
    if x.ndim != 2:
        raise ValueError(f"expected (timesteps, channels), got shape {x.shape}")
    n_timesteps = x.shape[0]
    windows = [
        x[start : start + win_len]
        for start in range(0, n_timesteps - win_len + 1, step)
    ]
    if not windows:
        return np.empty((0, win_len, x.shape[1]))
    return np.stack(windows, axis=0)
