# Build context: dashboard/
# Builds the Next.js dashboard and serves it on port 3000.
#
# Usage (from repo root):
#   docker compose --profile full up
FROM node:20-alpine
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
ENV NEXT_TELEMETRY_DISABLED=1
ARG NEXT_PUBLIC_API_URL=http://localhost:8000
ENV NEXT_PUBLIC_API_URL=$NEXT_PUBLIC_API_URL
RUN npm run build
EXPOSE 3000
ENV PORT=3000
CMD ["npm", "start"]
