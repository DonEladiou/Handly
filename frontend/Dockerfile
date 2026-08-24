FROM node:24-alpine

WORKDIR /app

COPY package.json package-lock.json ./
RUN npm install

COPY . .

EXPOSE 5173

# Usamos --host para exponer el servidor fuera del contenedor
CMD ["npm", "run", "dev", "--", "--host"]
