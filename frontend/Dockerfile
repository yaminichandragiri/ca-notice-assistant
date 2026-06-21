FROM node:22-alpine

WORKDIR /app

COPY package*.json ./

RUN npm install

COPY . .

EXPOSE 3000

# Use host network for Vite so hot reload works properly inside docker
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0", "--port", "3000"]
