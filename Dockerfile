FROM python:3.11-slim

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1

COPY pyproject.toml README.md ./
COPY src ./src
# Instalación editable: los archivos del frontend (src/restaurante/web) se sirven desde src/.
RUN pip install --no-cache-dir -e .

# La carpeta del registro de actividad debe poder escribirla el usuario de la aplicación.
RUN useradd --system --no-create-home appuser && mkdir log && chown appuser log
USER appuser

EXPOSE 8000
CMD ["uvicorn", "restaurante.main:app", "--host", "0.0.0.0", "--port", "8000"]
