FROM python:3.10-slim
WORKDIR /app
RUN pip install aiogram asyncpg
COPY app/ .
CMD ["python", "publisher.py"]