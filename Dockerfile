FROM node:22-alpine AS admin-build
WORKDIR /workspace/admin-panel
COPY admin-panel/package*.json ./
RUN npm install --no-audit --no-fund
COPY admin-panel/ ./
RUN npm run build

FROM python:3.10-slim
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
COPY --from=admin-build /workspace/static/admin ./static/admin
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
