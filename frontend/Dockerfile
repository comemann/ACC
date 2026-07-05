# 웹(정적파일 + 리버스 프록시) 이미지 — 2단계 빌드
# 폐쇄망 배포: npm 의존성은 온라인망 빌드 시점에만 필요, 최종 이미지는 nginx+정적파일만 포함
FROM node:20-slim AS build
WORKDIR /build
COPY package.json package-lock.json ./
RUN npm ci
COPY index.html vite.config.js ./
COPY src ./src
RUN npm run build

FROM nginx:1.27-alpine
COPY --from=build /build/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
