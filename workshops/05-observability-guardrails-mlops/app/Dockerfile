FROM python:3.13-slim
WORKDIR /app
RUN pip install --no-cache-dir uv
COPY pyproject.toml ./
COPY w5 ./w5
COPY data ./data
RUN uv pip install --system --no-cache .
EXPOSE 8000
HEALTHCHECK CMD python -c "import urllib.request;urllib.request.urlopen('http://localhost:8000/health')"
CMD ["uvicorn", "w5.api:app", "--host", "0.0.0.0", "--port", "8000"]
