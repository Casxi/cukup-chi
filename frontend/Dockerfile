# Frontend Dockerfile
FROM node:20-alpine

WORKDIR /app
COPY package.json package-lock.json* /app/
RUN npm ci || npm i

COPY . /app
ENV VITE_API_BASE=http://localhost:8001
EXPOSE 5174
CMD ["npm","run","dev","--","--host","0.0.0.0","--port","5174"]
