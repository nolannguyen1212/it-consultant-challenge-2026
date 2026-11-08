FROM node:24-slim AS base
WORKDIR /repo/apps/web
COPY apps/web/package.json apps/web/package-lock.json ./
RUN npm ci
COPY apps/web ./

FROM base AS runtime
ENV WEB_HOST=0.0.0.0
EXPOSE 5173
CMD ["npm", "run", "dev"]

FROM base AS check
RUN npm run lint && npm run typecheck && npm run build

FROM mcr.microsoft.com/playwright:v1.65.0-noble AS recorder
RUN apt-get update \
  && apt-get install -y --no-install-recommends ffmpeg fonts-ibm-plex fonts-liberation \
  && rm -rf /var/lib/apt/lists/*
WORKDIR /repo/apps/web
COPY apps/web/package.json apps/web/package-lock.json ./
RUN npm ci
COPY apps/web ./
ENV DEMO_OUTPUT_DIR=/round/out DEMO_SOURCE_DIR=/round/sources DEMO_BASE_URL=http://web:5173
CMD ["node", "--experimental-strip-types", "demo/record.ts"]
