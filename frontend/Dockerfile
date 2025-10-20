FROM node:22-alpine
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
RUN npx ng build --configuration=production
EXPOSE 4200
CMD ["npx", "http-server", "dist/frontend", "-p", "4200", "--cors"]