FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN pip install PySocks httpx
COPY . .

ENV PYTHONPATH=/app

CMD ["python", "publisher.py"]