FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN useradd --create-home --uid 10001 wumpus
COPY --chown=wumpus:wumpus src ./src
COPY --chown=wumpus:wumpus templates ./templates
COPY --chown=wumpus:wumpus static ./static
COPY --chown=wumpus:wumpus docs/results ./docs/results
COPY --chown=wumpus:wumpus app.py main.py ./
RUN mkdir /app/results && chown wumpus:wumpus /app/results
USER wumpus
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/healthz', timeout=2)"
CMD ["waitress-serve", "--listen=0.0.0.0:8080", "--threads=4", "--connection-limit=100", "--max-request-body-size=4096", "app:app"]
