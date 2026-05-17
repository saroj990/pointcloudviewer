FROM nginx:1.27-alpine

RUN apk add --no-cache curl

COPY docker/nginx/nginx.conf /etc/nginx/nginx.conf

RUN addgroup -g 1000 app && adduser -D -u 1000 -G app app

EXPOSE 80

HEALTHCHECK CMD curl -f http://localhost/health || exit 1
