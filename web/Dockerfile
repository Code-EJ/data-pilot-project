FROM node:22-alpine

WORKDIR /app

COPY package.json package-lock.json .
RUN npm ci --include=dev

COPY . .
ARG NEXT_PUBLIC_API_ORIGIN=""
ENV NEXT_PUBLIC_API_ORIGIN=${NEXT_PUBLIC_API_ORIGIN}
RUN npm run build

EXPOSE 3000

CMD ["npm", "run", "start"]
