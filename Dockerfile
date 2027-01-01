FROM node:22-alpine
WORKDIR /app
RUN chown node:node /app
USER node
COPY package.json package-lock.json ./
RUN npm ci --no-fund --no-audit
COPY vite.config.js ./
COPY web ./web
ENV NODE_ENV=development
EXPOSE 3000
CMD ["npm","run","dev","--","--host","0.0.0.0","--strictPort"]
