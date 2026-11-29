# One image definition for the three Vite clients (web, h5, admin).
# Build context is the repository root:
#   docker build -f docker/web.Dockerfile --build-arg APP=h5 .
FROM node:22-alpine AS build
ARG APP
# Empty = same-origin requests; nginx below proxies the API paths.
ARG VITE_API_BASE=""
ENV VITE_API_BASE=$VITE_API_BASE
WORKDIR /src
COPY ${APP}/package.json ${APP}/package-lock.json ${APP}/
RUN cd ${APP} && npm ci
COPY brand brand
COPY ${APP} ${APP}
RUN cd ${APP} && npm run build

FROM nginx:1.27-alpine
ARG APP
COPY docker/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /src/${APP}/dist /usr/share/nginx/html
EXPOSE 80
