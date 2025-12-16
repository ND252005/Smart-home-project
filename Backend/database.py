import os
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.ext.declarative import declarative_base

load_dotenv()
DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
DB_USER = os.getenv("DB_USER", "admin_duc")
DB_PASSWORD = os.getenv("DB_PASSWORD", "adminduc123")
DB_NAME = os.getenv("DB_NAME", "smarthome_db")
DB_PORT = os.getenv("DB_PORT", "3306")

SQLALCHEMY_DATABASE_URL = f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

# --- 1. Chuỗi kết nối MySQL ---
# Thay thế thông tin của bạn vào đây
# Định dạng: mysql+pymysql://<user>:<password>@<host>:<port>/<database_name>
# SQLALCHEMY_DATABASE_URL = f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}@localhost:{DB_PORT}/{DB_NAME}"

# Khởi tạo Engine
# echo=True để hiển thị các câu lệnh SQL được tạo ra (hữu ích khi debug)
engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    pool_recycle=3600 # Tự động kết nối lại sau 1 giờ nếu idle
)

# Cấu hình SessionLocal
# Phiên này sẽ được sử dụng để tương tác với database
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Khởi tạo Base cho các Models
# Đây là lớp cơ sở mà các model database của chúng ta sẽ thừa kế
Base = declarative_base()


# --- 2. Dependency cho FastAPI (Quản lý Session) ---
# Hàm này sẽ được FastAPI sử dụng để mở và đóng session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()