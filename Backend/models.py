from sqlalchemy import Column, Integer, String, ForeignKey, Table, DateTime, Boolean, Float
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from database import Base 

# ❌ XÓA BẢNG TRUNG GIAN (user_home_association) vì không cần dùng nữa

# --- 1. BẢNG USER ---
class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    password_hash = Column(String(100), nullable=False)
    display_name = Column(String(100))
    email = Column(String(100), unique=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Sửa: Quan hệ 1-N (Một user sở hữu nhiều nhà)
    homes = relationship("Home", back_populates="owner")

# --- 2. BẢNG HOME ---
class Home(Base):
    __tablename__ = "homes"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # THÊM: Cột owner_id để nối với User
    owner_id = Column(Integer, ForeignKey("users.id"))
    
    # Sửa: Quan hệ với User đổi tên thành 'owner' cho rõ nghĩa
    owner = relationship("User", back_populates="homes")
    
    esps = relationship("ESP32", back_populates="home")

# --- 3, 4, 5. CÁC BẢNG KHÁC GIỮ NGUYÊN ---
# (Device, ESP32, SensorData không cần sửa gì cả)
class Device(Base):
    __tablename__ = "devices"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(50))
    display_name = Column(String(100))
    status_value = Column(Integer, default=0) 
    esp_hash_id = Column(String(50), ForeignKey("esps.hash_id"))
    home_id = Column(Integer, ForeignKey("homes.id"))
    parent_esp = relationship("ESP32", back_populates="devices")
    home = relationship("Home")

class ESP32(Base):
    __tablename__ = "esps"
    hash_id = Column(String(50), primary_key=True, index=True)
    name = Column(String(100))
    home_id = Column(Integer, ForeignKey("homes.id"))
    is_active = Column(Boolean, default=False)
    last_seen = Column(DateTime(timezone=True), nullable=True)
    is_sensor = Column(Boolean, default=True) 
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    home = relationship("Home", back_populates="esps")
    devices = relationship("Device", back_populates="parent_esp")
    sensor_logs = relationship("SensorData", back_populates="sensor_esp")

class SensorData(Base):
    __tablename__ = "sensor_data"
    id = Column(Integer, primary_key=True, index=True)
    esp_hash_id = Column(String(50), ForeignKey("esps.hash_id"))
    temperature = Column(Float)
    humidity = Column(Float)
    gas_detect = Column(Float)
    timestamp = Column(DateTime(timezone=True), server_default=func.now())
    sensor_esp = relationship("ESP32", back_populates="sensor_logs")