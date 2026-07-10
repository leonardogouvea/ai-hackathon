# /infra

Docker orchestration and deployment configuration.

**Convention:** each service owns its own Dockerfile in its own folder (`model/train.Dockerfile`,
`api/Dockerfile`, `dashboard/Dockerfile`). `/infra` only holds what ties them together —
`docker-compose.yml` (#35) — plus cross-cutting deployment docs. `/data` and `/docs` aren't
services, so they don't get a Dockerfile; they're mounted as a shared volume instead.

- `docker-compose.yml` for the public demo: `api`, `dashboard` services + a shared volume for
  the exported model (see [#35](https://github.com/leonardogouvea/ai-hackathon/issues/35))
- Inference runs on CPU in the public demo; only training needs the GPU

**GPU credit discipline:** stop/destroy AMD Developer Cloud instances after each training
session — check `rocm-smi` and `torch.cuda.is_available()` before any long run.

See [#31](https://github.com/leonardogouvea/ai-hackathon/issues/31)–[#38](https://github.com/leonardogouvea/ai-hackathon/issues/38) for the task breakdown.

## GPU credit monitoring — checklist (#34)

AMD Developer Cloud credits are limited. Follow this process every training session:

**Before starting a GPU instance:**
```bash
# Check current credit balance at https://amd.digitalocean.com → Billing
# Confirm you have enough for the planned run (~$0.50–$2.00 per training session)
```

**Before running training — sanity check:**
```bash
rocm-smi                                              # GPU must appear (AMD Instinct MI300X)
python3 -c "import torch; print(torch.cuda.is_available())"   # must print True
python3 -c "import torch; print(torch.cuda.get_device_name(0))"
```

**After each training session — mandatory:**
```bash
# 1. Save the checkpoint before anything else
ls -lh model/exports/cnn_lstm.pt

# 2. Copy artifacts back to your local machine
scp -i ~/.ssh/wifallwatch root@134.199.199.243:~/wifallwatch/model/exports/cnn_lstm.pt ./model/exports/
scp -i ~/.ssh/wifallwatch root@134.199.199.243:~/wifallwatch/model/exports/normalizer.npz ./model/exports/
scp -i ~/.ssh/wifallwatch root@134.199.199.243:~/wifallwatch/model/exports/pca.pkl ./model/exports/

# 3. Stop or destroy the GPU droplet on amd.digitalocean.com
#    → Power Off is enough if you need it again soon
#    → Destroy if training is complete (saves credits)
```

**GPU instance in use:** `134.199.199.243` (AMD Developer Cloud, AMD Instinct MI300X)
**Production API** runs on this same server — do NOT destroy the droplet, only stop training containers.

## Training image (#31)

[`model/train.Dockerfile`](../model/train.Dockerfile) builds
`FROM rocm/pytorch:rocm7.2.4_ubuntu24.04_py3.12_pytorch_2.10.0_ORT_1.23.2` (pinned tag, not
`:latest`, so the training environment doesn't drift mid-hackathon) and installs only
`model/requirements-train.txt` — deliberately **not** `torch`/`torchvision`, since those already
ship ROCm-linked in the base image; reinstalling them via pip would silently swap in a CPU/CUDA
build and break GPU training.

```bash
# from repo root — the Dockerfile lives in /model but the build context is the repo root
docker build -f model/train.Dockerfile -t fall-detection-train .
```

**Not yet verified locally.** The `rocm/pytorch` base image is 15-25GB, and this dev machine
only has ~14GB free (mostly used by unrelated local Docker images from other projects). Rather
than deleting those, we're deferring the actual `docker build` verification to the AMD Developer
Cloud GPU instance once it's provisioned (#32) — that machine will have plenty of disk and is
where training runs anyway, same reasoning as the dataset download in `/data/README.md`.
The Dockerfile itself follows the required pattern (official base image, no from-scratch ROCm
build, pinned tag) so it should build cleanly; if it doesn't, fix forward on the GPU instance
before relying on it for #33.
