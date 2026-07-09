FROM ghcr.io/astral-sh/uv:python3.12-bookworm

WORKDIR /work
COPY pyproject.toml uv.lock ./

RUN uv sync --frozen --no-install-project

CMD ["/bin/bash"]
