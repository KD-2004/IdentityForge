FROM python:3.12.10-slim

WORKDIR /app
RUN useradd -m -u 10001 appuser

COPY pyproject.toml ./
RUN pip install --no-cache-dir .

COPY backend/ ./backend/
RUN chown -R appuser:appuser /app
USER appuser

EXPOSE 8001
CMD ["uvicorn", "app.main:app", "--app-dir", "backend", "--host", "0.0.0.0", "--port", "8001"]
