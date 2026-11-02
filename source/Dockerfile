FROM python:3.13-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY access_mgmt/ access_mgmt/

CMD ["uvicorn", "access_mgmt.main:app", "--host", "0.0.0.0", "--port", "8000"]
