# Equipment Rental Management - Flask app image (CISC-327 Assignment 4)
#
# Build:  docker build -t cisc327-a4 .
# Run:    docker run --rm -p 5000:5000 cisc327-a4
# Then open http://localhost:5000/ . Data is kept in memory only and is
# lost when the container stops.

FROM python:3.12-slim

# No .pyc files in the image; log output appears immediately in docker logs.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Install dependencies first so this layer is cached between code changes.
COPY requirements.txt .
RUN pip install -r requirements.txt

# Copy only what the application needs to run (no tests, no git history).
COPY run.py notification_service.py ./
COPY app ./app

# Run as an unprivileged user rather than root.
RUN useradd --create-home --uid 10001 appuser
USER appuser

EXPOSE 5000

# Bind to 0.0.0.0 so the server is reachable from outside the container.
CMD ["flask", "--app", "run", "run", "--host=0.0.0.0", "--port=5000"]
