# API + pipeline. Model weights are not baked in: ./models is mounted read-only (see docker-compose.yml).
FROM python:3.10-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
RUN apt-get update && apt-get install -y --no-install-recommends libgl1 libglib2.0-0 tesseract-ocr
# CPU wheels first: the default ones pull several GB of CUDA libraries
RUN pip install torch==2.14.1+cpu torchvision==0.29.2+cpu --index-url https://download.pytorch.org/whl/cpu --extra-index-url https://pypi.org/simple
COPY requirements.txt .
RUN pip install -r requirements.txt ultralytics==8.4.231
COPY vericlaim vericlaim
COPY api api
COPY tools tools
COPY contracts contracts
COPY data/synthetic-dataset data/synthetic-dataset
COPY data/sample-claim data/sample-claim
COPY results/eval-report.json results/eval-report.json
RUN useradd --create-home app && mkdir -p storage && chown app storage
USER app
EXPOSE 8000
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
