"""Dimensionality reduction over the CSI channel axis (30 subcarriers x 3 antennas)."""
import numpy as np
from sklearn.decomposition import PCA


def fit_pca(x_train: np.ndarray, n_components: int) -> PCA:
    """Fit PCA on the channel axis, pooling all samples and timesteps.

    x_train: shape (n_samples, timesteps, channels). PCA is fit on
    (n_samples * timesteps, channels) so the same channel-space projection
    applies at every timestep.
    """
    n_samples, timesteps, channels = x_train.shape
    flat = x_train.reshape(n_samples * timesteps, channels)
    pca = PCA(n_components=n_components, random_state=0)
    pca.fit(flat)
    return pca


def apply_pca(x: np.ndarray, pca: PCA) -> np.ndarray:
    n_samples, timesteps, channels = x.shape
    flat = x.reshape(n_samples * timesteps, channels)
    reduced = pca.transform(flat)
    return reduced.reshape(n_samples, timesteps, pca.n_components_)
