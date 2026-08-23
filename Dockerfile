FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copie tous les scripts Python (principal + tests)
COPY *.py .
COPY data/ ./data/

# Commande par défaut au lancement du conteneur
CMD ["python", "observatoire_simple.py"]