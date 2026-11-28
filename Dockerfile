# Image de l'application BVC Data (Streamlit) - Bourse de Casablanca
#   docker build -t bvc-data .
#   docker run --rm -p 8501:8501 bvc-data          -> http://localhost:8501

# Image de base officielle, légère (Debian "slim" + Python 3.11)
FROM python:3.11-slim

# Pas de fichiers .pyc, logs affichés immédiatement, pas de cache pip dans l'image
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# 1) Les dépendances d'abord : cette couche reste en cache tant que requirements.txt ne change pas,
#    donc modifier le code ne relance pas toute l'installation.
COPY requirements.txt .
RUN pip install -r requirements.txt

# 2) Puis le code, qui change souvent (les fichiers exclus sont listés dans .dockerignore)
COPY . .

# 3) L'application tourne avec un utilisateur sans droits administrateur
RUN useradd --create-home appuser && chown -R appuser /app
USER appuser

# Port d'écoute de Streamlit (documentation ; c'est "docker run -p" qui l'ouvre vraiment)
EXPOSE 8501

# Docker vérifie régulièrement que l'application répond
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8501/_stcore/health')" || exit 1

# Commande lancée au démarrage du conteneur
CMD ["streamlit", "run", "app.py", "--server.address=0.0.0.0", "--server.port=8501", "--server.headless=true"]
