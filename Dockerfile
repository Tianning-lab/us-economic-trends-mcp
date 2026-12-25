FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY economic_api ./economic_api
USER 65534:65534
CMD ["python", "-m", "economic_api.mcp_server"]
