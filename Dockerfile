FROM python:3.12-slim
WORKDIR /app
COPY requirements-docker.txt .
RUN pip install --no-cache-dir --retries 10 -r requirements-docker.txt
RUN pip install --no-cache-dir --retries 10 --no-deps drain3
COPY ml ./ml
ENTRYPOINT ["python"]
CMD ["ml/models/train_iforest.py"]
