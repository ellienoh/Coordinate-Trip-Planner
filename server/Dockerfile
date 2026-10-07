FROM python:3.13-slim

WORKDIR /app

RUN pip install uv

COPY pyproject.toml uv.lock ./

RUN uv sync --no-dev --frozen

COPY app.py extensions.py lambda_function.py migrate_handler.py ./
COPY models/ models/
COPY migrations/ migrations/

COPY entrypoint.sh ./
RUN chmod +x entrypoint.sh

EXPOSE 5001

ENTRYPOINT ["./entrypoint.sh"]
