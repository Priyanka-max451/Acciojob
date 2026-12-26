FROM python:3.13-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt && python -m pip check
COPY *.py *.sql approval.html pyproject.toml ./
ARG FETCH_DATASET=0
RUN if [ "$FETCH_DATASET" = "1" ]; then python -c "from urllib.request import urlretrieve; urlretrieve('https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797832421911-twiggy_genie_v1.zip', 'dataset.zip')" && python seed.py --audit; fi
USER 65532:65532
EXPOSE 8000
CMD ["sh","-ec","python migrate.py && python seed.py && exec uvicorn api:app --host 0.0.0.0 --port 8000 --no-access-log"]

