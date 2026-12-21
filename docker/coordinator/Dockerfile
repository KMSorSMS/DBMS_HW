FROM python:3.13-slim

WORKDIR /app

COPY docker/coordinator/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -i https://pypi.tuna.tsinghua.edu.cn/simple -r /app/requirements.txt

COPY coordinator /app/coordinator
COPY web /app/web
COPY scripts /app/scripts

EXPOSE 28080

CMD ["uvicorn", "coordinator.app:app", "--host", "0.0.0.0", "--port", "28080", "--workers", "1"]
