# Pre-work — do this before the day

> ⚠️ The workshop is 7 hours, and setup takes two of them if it is not done in advance. **Anyone who arrives without this done will not keep up.**

## 1. Install

| Tool | Check |
|---|---|
| Git | `git --version` |
| make | `make --version` (macOS: `xcode-select --install`) |
| uv | `uv --version` · install: `curl -LsSf https://astral.sh/uv/install.sh \| sh` |
| Docker + Compose v2 | `docker --version` (24+) · `docker compose version` (v2) |

No system Python needed: uv installs **Python 3.13** for the project. On Windows, use **WSL 2**.

## 2. Clone, then set up every branch

Do it at home, on your own connection: it downloads the models (~3 GB) and the Docker images.

```bash
git clone https://github.com/MLOpsMENACommunity/legal-rag-workshop-day.git
cd legal-rag-workshop-day

git checkout workshop-1-data && make setup && make check
# put your LLM settings in .env (LLM_BASE_URL, LLM_API_KEY, LLM_MODEL), then:
for b in workshop-2-rag workshop-3-evaluation workshop-4-serving workshop-5-observability; do
  git checkout $b && make setup && make up && make index && make check && make down
done
```

Each branch's own `PREWORK.md` lists what its `make check` verifies.

## 3. The PDF (Workshop 1)

Download the Egyptian Civil Code from the [MLOps Practitioner handbook](https://drive.google.com/file/d/1NTXz0iNCPitlRezNLLqeDms8SVUZ8MGW/view), **Project 2**, and save it as `data/raw/civil_code_1948.pdf`.

## 4. GPU or CPU

`HW=auto` (default) picks the GPU only when `nvidia-smi` works and Docker can use it; force CPU with `HW=cpu`. `LLM=api` (default) uses the API in `.env`; `LLM=local` (NVIDIA GPU, Workshop 4 on) runs vLLM.

## 5. If `make check` is red

Fix the first red line (it ends with `FIX:`), then run `make check` again. `make doctor` shows your setup without printing secrets. Still stuck? Post the red line and the `make doctor` output in the workshop group **before** the day, not on the day.

---

## Bring on the day

- Laptop and charger
- A GitHub account
- Everything above green
