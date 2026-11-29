FROM python:3.12.8-slim
RUN pip install --no-cache-dir numpy==2.3.5 scipy==1.16.3
WORKDIR /app
COPY walker.py walker_params.json /app/
