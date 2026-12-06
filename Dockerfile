FROM python:3.12.8-slim
WORKDIR /app
COPY src/ src/
COPY data/ data/
CMD ["python", "-m", "src.main", "data/sample.json"]
