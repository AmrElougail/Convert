FROM python:3.11-slim

RUN apt-get update && apt-get install -y --no-install-recommends     libreoffice     libreoffice-writer     libreoffice-common     libreoffice-core     poppler-utils     tesseract-ocr tesseract-ocr-eng tesseract-ocr-ar     && apt-get clean && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY . /app
RUN pip install --no-cache-dir -r requirements.txt

ENV FLASK_APP=app.py
ENV FLASK_RUN_HOST=0.0.0.0
ENV FLASK_RUN_PORT=8080

EXPOSE 8080
CMD ["flask","run","--host=0.0.0.0","--port=8080"]
