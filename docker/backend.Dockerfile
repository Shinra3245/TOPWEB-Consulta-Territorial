# API FastAPI de Consulta Territorial (desarrollo y demostración LOCAL). Contexto de construcción: la raíz del repositorio.
# No contiene claves ni credenciales: todo llega por variables de entorno en tiempo de ejecución.
FROM python:3.12-slim AS base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app
COPY backend/requirements.txt /app/backend/requirements.txt
RUN pip install -r /app/backend/requirements.txt
COPY backend /app/backend
# Los CSV documentales T02 que lee `python -m app.services.carga_dataset` (RAIZ/docs/semana-1/...)
COPY docs/semana-1/catalogo-20-localidades.csv docs/semana-1/coordenadas-20-localidades.csv /app/docs/semana-1/
RUN useradd --system --uid 10001 --no-create-home topweb && chown -R topweb /app
COPY docker/entrypoint.sh /app/entrypoint.sh
USER topweb
WORKDIR /app/backend
ENTRYPOINT ["/app/entrypoint.sh"]
ENV TOPWEB_HOST=0.0.0.0 TOPWEB_PORT=8018
EXPOSE 8018
# Variante SOLO para demostración local con Firebase SIMULADO (tokens firmados con una clave efímera). No es el servicio real.
FROM base AS simulado
USER root
COPY tests/backend/firebase_helpers.py /app/simulado/firebase_helpers.py
COPY docker/servidor_simulado.py /app/simulado/servidor_simulado.py
RUN chown -R topweb /app/simulado
USER topweb
CMD ["python", "/app/simulado/servidor_simulado.py"]

# Etapa final = servicio real (la que se construye por omisión)
FROM base AS api
# La migración NO corre al arrancar: es un paso explícito (servicio `migrar` de compose).
CMD ["sh", "-c", "exec uvicorn app.main:app --host \"$TOPWEB_HOST\" --port \"$TOPWEB_PORT\""]
