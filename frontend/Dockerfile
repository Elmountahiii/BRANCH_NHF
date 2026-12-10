# Build context is the repository root: the mock layer imports a few files from outside frontend/.
FROM node:22-alpine AS build
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend ./
COPY data/synthetic-dataset /app/data/synthetic-dataset
COPY data/sample-claim /app/data/sample-claim
COPY tests/fixtures /app/tests/fixtures
COPY results/eval-report.json /app/results/eval-report.json
# empty API URL = same origin; nginx forwards /api to the API container
RUN VITE_API_URL= VITE_USE_MOCKS=false npm run build

FROM nginx:alpine
COPY frontend/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/frontend/dist /usr/share/nginx/html
