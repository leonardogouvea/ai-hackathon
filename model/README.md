# /model

CSI data pipeline and fall detection model.

- Preprocessing: denoising, normalization, sliding window, PCA
- Training: CNN-LSTM on WiFi CSI time series (PyTorch + ROCm on AMD Instinct GPUs)
- Classes: `fall`, `lying`, `idle`, `transition`, `walking`
- Fallback if the CNN-LSTM doesn't converge: classic CSI features + Random Forest
- Outputs: exported model + standalone inference script, written to the shared Docker volume used by `/api`

See [#17](https://github.com/leonardogouvea/ai-hackathon/issues/17)–[#23](https://github.com/leonardogouvea/ai-hackathon/issues/23) for the task breakdown.
