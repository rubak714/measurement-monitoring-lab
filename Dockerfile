FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY src/measurelab measurelab
COPY config/equipment.yaml config/equipment.yaml
RUN useradd --create-home lab && mkdir /state /outbox && chown lab /state /outbox
USER lab
ENV PYTHONUNBUFFERED=1
