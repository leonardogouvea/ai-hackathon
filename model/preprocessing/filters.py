"""Denoising and normalization for CSI amplitude windows.

The Hampel filter is adapted from niyelhassan/csi-fall-dsp's filter_ham.py
(MIT licensed), which applies it to raw continuous per-subcarrier columns.
Here it's vectorized to work on pre-windowed arrays of shape
(n_samples, timesteps, channels), operating independently per sample and
per channel along the timestep axis.
"""
import numpy as np


def hampel_filter(x: np.ndarray, n_sigmas: float = 3.0) -> np.ndarray:
    """Replace outlier points (> n_sigmas * MAD from the median) with the median.

    x: array of shape (..., timesteps, channels). Filtering is applied along
    the timesteps axis (-2), independently per channel and per sample.
    """
    median = np.median(x, axis=-2, keepdims=True)
    mad = np.median(np.abs(x - median), axis=-2, keepdims=True)
    is_outlier = np.abs(x - median) > n_sigmas * mad
    return np.where(is_outlier, median, x)


def fit_normalizer(x_train: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Compute per-channel mean/std from the training split only (no leakage).

    x_train: shape (n_samples, timesteps, channels). Returns (mean, std),
    each of shape (channels,).
    """
    mean = x_train.mean(axis=(0, 1))
    std = x_train.std(axis=(0, 1))
    std = np.where(std < 1e-8, 1.0, std)  # avoid divide-by-zero on dead channels
    return mean, std


def apply_normalizer(x: np.ndarray, mean: np.ndarray, std: np.ndarray) -> np.ndarray:
    return (x - mean) / std
