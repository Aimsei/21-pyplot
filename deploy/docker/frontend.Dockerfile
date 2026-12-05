# Image multi-stage Frontend React (Vite) + Reverse-proxy Nginx (point d'entrée unique)
FROM node:22-alpine AS builder

WORKDIR /src

# pnpm 9.x : le lockfile (lockfileVersion 9.0) a été généré avec pnpm 9.15.0.
# pnpm 12 appliquerait sa politique minimumReleaseAge et bloquerait le build.
RUN npm install -g pnpm@9.15.0

COPY frontend/package.json frontend/pnpm-lock.yaml ./
RUN pnpm install --frozen-lockfile

COPY frontend/ ./
RUN pnpm build

FROM nginxinc/nginx-unprivileged:1.27-alpine

COPY deploy/proxy/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=builder /src/dist /usr/share/nginx/html

EXPOSE 8080

HEALTHCHECK --interval=15s --timeout=5s --start-period=10s --retries=3 \
    CMD wget -q -O /dev/null http://127.0.0.1:8080/nginx-health || exit 1
