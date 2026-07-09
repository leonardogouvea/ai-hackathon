# Training image for the CNN-LSTM fall-detection model.
# Built on the official AMD ROCm PyTorch image — never build ROCm from scratch.
# Build from repo root: docker build -f model/train.Dockerfile -t fall-detection-train .
# See infra/README.md and https://hub.docker.com/r/rocm/pytorch/tags for available tags.
FROM rocm/pytorch:rocm7.2.4_ubuntu24.04_py3.12_pytorch_2.10.0_ORT_1.23.2

WORKDIR /workspace

# Only project-specific dependencies here — torch/torchvision already ship
# ROCm-linked in the base image. Reinstalling them via pip would silently
# replace the ROCm build with a CPU/CUDA wheel and break GPU training.
COPY model/requirements-train.txt .
RUN pip install --no-cache-dir -r requirements-train.txt

COPY model/ .

CMD ["python", "train.py"]
