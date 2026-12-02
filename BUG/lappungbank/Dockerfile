FROM python:3.12-slim
WORKDIR /app
COPY app.py ./
COPY core/ ./core/
COPY modules/ ./modules/
COPY static/ ./static/
RUN mkdir -p data/uploads
EXPOSE 8080
CMD ["python", "-u", "app.py", "--host", "0.0.0.0", "--port", "8080"]
