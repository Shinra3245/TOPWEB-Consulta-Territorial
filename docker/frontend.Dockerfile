# Frontend React/Vite compilado y servido con `vite preview` (demostración LOCAL; no es un servidor de producción).
# Contexto: la raíz del repositorio. Las variables VITE_FIREBASE_* se incrustan al compilar (build args, vacías por omisión).
FROM node:22-alpine
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend ./
ARG VITE_FIREBASE_API_KEY=
ARG VITE_FIREBASE_AUTH_DOMAIN=
ARG VITE_FIREBASE_PROJECT_ID=
ARG VITE_FIREBASE_APP_ID=
ENV VITE_FIREBASE_API_KEY=$VITE_FIREBASE_API_KEY VITE_FIREBASE_AUTH_DOMAIN=$VITE_FIREBASE_AUTH_DOMAIN \
    VITE_FIREBASE_PROJECT_ID=$VITE_FIREBASE_PROJECT_ID VITE_FIREBASE_APP_ID=$VITE_FIREBASE_APP_ID
RUN npm run build
RUN chown -R node /app
USER node
# `vite preview` reutiliza server.proxy: /api -> VITE_API_TARGET (por omisión http://api:8018 dentro de la red de compose)
ENV VITE_API_TARGET=http://api:8018
EXPOSE 5188
CMD ["npx", "vite", "preview", "--host", "0.0.0.0", "--port", "5188", "--strictPort"]
