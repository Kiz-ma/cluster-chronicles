# Build the React Application
FROM node:18-slim AS build
WORKDIR /app
COPY package.json ./
RUN npm install
COPY . .
RUN npm run build

# Serve with Nginx
FROM nginx:stable-alpine

# Pointing to the local copied nginx config file in build context
COPY nginx-container.conf /etc/nginx/conf.d/default.conf

# Copy the static build files from the first stage
COPY --from=build /app/dist /usr/share/nginx/html

EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]