FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src/app.py .
COPY src/app_secure.py .
COPY src/security_fixes.py .
COPY templates/ ./templates/

EXPOSE 5000 5001

# Healthcheck flexible - verifica que al menos un Puerto responda
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import requests; r1=requests.get('http://localhost:5000/', timeout=3); r2=requests.get('http://localhost:5001/', timeout=3); exit(0 if r1.status_code or r2.status_code else 1)"

# Default ejecuta app vulnerable; usar 'command: python app_secure.py' en docker-compose para seguridad
CMD ["python", "app.py"]