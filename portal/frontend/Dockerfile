FROM node:24-alpine AS build
WORKDIR /app

COPY package.json package-lock.json ./
RUN npm ci
COPY index.html tsconfig.json vite.config.ts ./
COPY src ./src
ARG AZURE_TENANT_ID
ARG ENTRA_PORTAL_CLIENT_ID
ARG ENTRA_API_CLIENT_ID
ENV AZURE_TENANT_ID=$AZURE_TENANT_ID \
    ENTRA_PORTAL_CLIENT_ID=$ENTRA_PORTAL_CLIENT_ID \
    ENTRA_API_CLIENT_ID=$ENTRA_API_CLIENT_ID
RUN npm run build

FROM nginxinc/nginx-unprivileged:1.27-alpine
COPY nginx.conf.template /etc/nginx/templates/default.conf.template
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 8080
