FROM node:24-bookworm-slim
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY app app
COPY next.config.mjs tsconfig.json ./
ENV API_URL=http://api:8000 NEXT_TELEMETRY_DISABLED=1
RUN npm run build
USER node
CMD ["npm","start"]
