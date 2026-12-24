FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY pyproject.toml ./
RUN apt-get update \
    && apt-get install --yes --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/* \
    && pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir ".[test]" semgrep bandit

COPY app ./app

RUN useradd --create-home --uid 10001 yaka \
    && mkdir -p /var/lib/yaka/codebases \
    && chown -R yaka:yaka /app /var/lib/yaka
USER yaka

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
