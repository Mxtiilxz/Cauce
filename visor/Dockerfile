# Contexto de build: raiz del repo (padre de visor/)
#   docker build -f visor/Dockerfile -t gemelo-visor .  &&  docker run -p 8080:80 gemelo-visor
FROM python:3.12-slim AS datos
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY gemelo gemelo
COPY configs configs
COPY resultados resultados
RUN python -m gemelo.export_web configs/kennedy_manquehue.yaml configs/vespucio_norte_ruta5.yaml --out /datos

FROM node:22-alpine AS web
WORKDIR /web
COPY visor/package.json visor/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY visor/ .
COPY --from=datos /datos public/data
COPY evidence/viewer/index.html public/evidencia/index.html
RUN npm run build

FROM nginx:alpine
COPY --from=web /web/dist /usr/share/nginx/html
EXPOSE 80
