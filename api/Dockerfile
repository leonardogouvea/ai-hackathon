# Build context must be the repo root:
#   docker build -f api/Dockerfile -t wifallwatch-api .
FROM python:3.12-slim

WORKDIR /app

# API Python dependencies
COPY api/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# FastAPI application
COPY api/app/ ./app/

# CNN-LSTM model modules needed at inference time
COPY model/inference.py      ./model/inference.py
COPY model/architecture.py   ./model/architecture.py
COPY model/__init__.py       ./model/__init__.py
COPY model/preprocessing/    ./model/preprocessing/

# Exported model artifacts (TorchScript + normalizer + PCA)
COPY model/exports/          ./model/exports/

# Pre-recorded demo scenario clips
COPY data/scenarios/         ./data/scenarios/

EXPOSE 8000

ENV MODEL_MODULE_DIR=/app/model
ENV MODEL_PATH=/app/model/exports/cnn_lstm.pt
ENV SCENARIOS_DIR=/app/data/scenarios

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
