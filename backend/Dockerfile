# ==========================================
# 1. BUILDER STAGE — exactly what you had
# ==========================================
FROM python:3.12-alpine AS builder

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

# Timezone (needed during build)
ENV TZ=Asia/Kolkata
RUN apk add --no-cache tzdata \
    && ln -snf /usr/share/zoneinfo/$TZ /etc/localtime \
    && echo $TZ > /etc/timezone

# Build tools (exactly as you had)
RUN apk add --no-cache \
    gcc \
    g++ \
    musl-dev \
    postgresql-dev \
    libffi-dev \
    openssl-dev \
    curl \
    && rm -rf /var/cache/apk/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt \
    && pip install --no-cache-dir gunicorn

# Copy application code
COPY .. ./backend/


# ==========================================
# 2. FINAL RUNTIME STAGE — with ALL needed shared libs
# ==========================================
FROM python:3.12-alpine

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

# Timezone
ENV TZ=Asia/Kolkata
RUN apk add --no-cache tzdata \
    && ln -snf /usr/share/zoneinfo/$TZ /etc/localtime \
    && echo $TZ > /etc/timezone

# Install ALL runtime dependencies (including scikit-learn's libs)
RUN apk add --no-cache \
    postgresql-client \
    libffi \
    openssl \
    curl \
    libgomp \
    libstdc++ \
    libgcc \
    musl \
    libpq

# Copy installed Python packages + binaries from builder
COPY --from=builder /usr/local/lib/python3.12/site-packages /usr/local/lib/python3.12/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin

# Copy application code
COPY --from=builder /app/backend ./backend/

# Create logs directory
RUN mkdir -p instance/logs

EXPOSE 5000

CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "4", "--threads", "2", "backend:create_app()"]