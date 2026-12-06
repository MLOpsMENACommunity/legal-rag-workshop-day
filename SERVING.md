# Run the app with Docker Compose

Use the Makefile: it picks the compose files for your hardware and LLM mode, and waits for the backend.

```bash
make setup      # dependencies, models (into your Hugging Face cache), images, backend image
make up         # qdrant, redis, indexer (skips when articles.json is unchanged), backend
make check
```

| Files | When |
|---|---|
| `docker-compose.yaml` | always: CPU, hosted LLM API from `.env` |
| `+ docker-compose.gpu.yaml` | `HW=gpu` (or `HW=auto` on a machine whose Docker can use the GPU) |
| `+ docker-compose.vllm.yaml` | `LLM=local`: vLLM serves `VLLM_MODEL` on the GPU and the backend uses it |

```bash
make up HW=cpu                 # any laptop
make up HW=gpu                 # embeddings and reranker on the GPU, generation still via the API
make up HW=gpu LLM=local       # everything on your GPU (warns if it has too little memory)
make down
```

The backend image is built for the torch variant of `HW` (`TORCH_VARIANT=cpu` keeps it small, `cu132` for GPU):
`arabic-legal-document-backend:cpu` or `:cu132`.

The models are read from your Hugging Face cache (`~/.cache/huggingface`, or `$HF_HOME`), mounted read-only, so the
containers do not download them again. `make models` fills the cache; set `HF_TOKEN` in `.env` if downloads are rate-limited.

When the backend is running, open [http://localhost:4000/docs](http://localhost:4000/docs) and try `POST /ask`.
Follow the logs with `docker compose logs -f indexer backend`. **Keep `.env` private; never commit it.**
