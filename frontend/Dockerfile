FROM node:22-alpine

WORKDIR /app
COPY package*.json ./
RUN npm install
COPY . .

# Zależności instalowane są też przy starcie: katalog node_modules leży w osobnym wolumenie,
# który po zmianie package.json mógłby zawierać nieaktualne pakiety.
CMD ["sh", "-c", "npm install --no-audit --no-fund && npm run dev"]
