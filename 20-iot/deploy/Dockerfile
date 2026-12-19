# Build context: the folder that holds 20-iot/ and 21-farmer-ui/ (see compose.yaml).
ARG BASE=python:3.12-slim
FROM ${BASE}
WORKDIR /app
COPY 20-iot/server/opinion/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt
COPY 20-iot/server/ ./server/
COPY 21-farmer-ui/web/ ./web/
RUN useradd --system --uid 10001 --no-create-home fyp && mkdir /data && chown fyp /data && chmod -R a+rX /app
USER 10001
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 FYP_DATA=/data FYP_AUTH=accounts FYP_TRUST_PROXY=1
EXPOSE 8770
HEALTHCHECK --interval=30s --timeout=5s --retries=3 CMD ["python", "-c", "import os,urllib.request; urllib.request.urlopen('http://127.0.0.1:8770' + os.environ.get('FYP_PREFIX','').rstrip('/') + '/api/v1/health', timeout=4)"]
CMD ["python", "server/server.py", "--host", "0.0.0.0", "--static", "/app/web"]
