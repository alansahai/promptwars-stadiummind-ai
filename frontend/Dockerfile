# --- Dependencies ------------------------------------------------------------
FROM node:20-alpine AS deps
WORKDIR /app
COPY package.json package-lock.json* ./
RUN npm ci

# --- Build --------------------------------------------------------------------
FROM node:20-alpine AS builder
WORKDIR /app
COPY --from=deps /app/node_modules ./node_modules
COPY . .
ARG NEXT_PUBLIC_API_URL=http://localhost:8000
ENV NEXT_PUBLIC_API_URL=$NEXT_PUBLIC_API_URL
RUN npm run build

# --- Runtime: standalone output, non-root ---------------------------------------
FROM node:20-alpine
WORKDIR /app
ENV NODE_ENV=production
RUN addgroup --system stadiummind && adduser --system --ingroup stadiummind stadiummind

COPY --from=builder --chown=stadiummind:stadiummind /app/.next/standalone ./
COPY --from=builder --chown=stadiummind:stadiummind /app/.next/static ./.next/static
COPY --from=builder --chown=stadiummind:stadiummind /app/public ./public

USER stadiummind
EXPOSE 3000
CMD ["node", "server.js"]
