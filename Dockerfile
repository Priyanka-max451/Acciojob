FROM python:3.13-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt && python -m pip check
COPY *.py *.sql approval.html pyproject.toml ./
USER 65532:65532
EXPOSE 8000
CMD ["sh","-ec","python migrate.py && python seed.py && exec uvicorn api:app --host 0.0.0.0 --port 8000 --no-access-log"]

