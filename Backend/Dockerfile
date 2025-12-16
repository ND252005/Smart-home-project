# Dùng Python 3.11 nhẹ
FROM python:3.9-slim

# Tạo thư mục app trong container
WORKDIR /app

# Copy requirements và cài
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy toàn bộ source code
COPY . .

# Expose port FastAPI
EXPOSE 8080

# Chạy ứng dụng với uvicorn
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8080"]