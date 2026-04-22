# Base image for backend
FROM python:3.11-slim as backend

WORKDIR /app
COPY backend/requirements_backend.txt .
RUN pip install --no-cache-dir -r requirements_backend.txt

COPY backend/ ./backend/
COPY .env .

# Base image for frontend
FROM node:20-slim as frontend

WORKDIR /app
COPY frontend/package*.json ./
RUN npm install

COPY frontend/ ./
RUN npm run build

# Final image
FROM python:3.11-slim

WORKDIR /app

# Copy backend
COPY --from=backend /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
COPY --from=backend /usr/local/bin /usr/local/bin
COPY --from=backend /app /app

# Copy frontend build
COPY --from=frontend /app/dist /app/frontend/dist

# Install a simple server for frontend or serve via FastAPI
RUN pip install static-ffmpeg # example additional dep

EXPOSE 8000

CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
