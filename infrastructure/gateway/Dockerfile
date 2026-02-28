# API Gateway - nginx reverse proxy for AI Fitness Coach
FROM nginx:alpine

# Remove default config
RUN rm /etc/nginx/conf.d/default.conf

# Copy gateway configuration
COPY nginx.conf /etc/nginx/nginx.conf

EXPOSE 8080 3001

CMD ["nginx", "-g", "daemon off;"]
