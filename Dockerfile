FROM python:3.11-slim

RUN apt-get update && apt-get install -y \
    chromium \
    chromium-driver \
    cron \
    && rm -rf /var/lib/apt/lists/*

ENV CHROMIUM_PATH=/usr/bin/chromium
ENV CHROMEDRIVER_PATH=/usr/bin/chromedriver

WORKDIR /app

COPY . /app

RUN pip install --no-cache-dir -r requirements.txt

# CMD ["python", "main.py"]
CMD ["tail", "-f", "/dev/null"]
