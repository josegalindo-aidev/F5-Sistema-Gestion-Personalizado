FROM python:3.11-slim

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1

COPY pyproject.toml README.md ./
COPY src ./src
# Instalación editable: los archivos del frontend (src/restaurante/web) se sirven desde src/.
RUN pip install --no-cache-dir -e .

RUN useradd --system --no-create-home appuser
USER appuser

EXPOSE 8000
CMD ["uvicorn", "restaurante.main:app", "--host", "0.0.0.0", "--port", "8000"]
