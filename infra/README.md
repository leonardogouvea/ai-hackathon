# /infra

Docker and deployment configuration.

- Training image based on the official `rocm/pytorch` base (no from-scratch ROCm builds)
- `docker-compose.yml` for the public demo: `api`, `dashboard`, `replay` services + a shared volume for the exported model
- Inference runs on CPU in the public demo; only training needs the GPU

**GPU credit discipline:** stop/destroy AMD Developer Cloud instances after each training
session — check `rocm-smi` and `torch.cuda.is_available()` before any long run.

See [#31](https://github.com/leonardogouvea/ai-hackathon/issues/31)–[#38](https://github.com/leonardogouvea/ai-hackathon/issues/38) for the task breakdown.
