FROM python:3.12-slim
WORKDIR /app
RUN mkdir /app/.runtime && chown 10001:10001 /app/.runtime && chmod 700 /app/.runtime
COPY server.py /app/bridge/server.py
USER 10001:10001
CMD ["python", "-B", "-u", "bridge/server.py"]
