from pydantic import BaseModel, EmailStr
from typing import List, Optional
from datetime import datetime

# ============================
# 1. SCHEMAS CHO DEVICE
# ============================
class DeviceBase(BaseModel):
    name: str
    # Thêm trường này để Web biết trạng thái Bật/Tắt (0/1)
    status_value: int = 0 

class DeviceCreate(DeviceBase):
    pass 

class Device(DeviceBase):
    id: int
    esp_hash_id: str
    home_id: Optional[int] = None
    display_name: Optional[str] = None

    class Config:
        from_attributes = True 

# Schema dùng để đổi tên thiết bị
class DeviceRenameSchema(BaseModel):
    display_name: str

# ============================
# 2. SCHEMAS CHO ESP32
# ============================
class ESPBase(BaseModel):
    hash_id: str
    name: str

class ESPCreate(ESPBase):
    home_id: int
    is_sensor: bool = True 

class ESP(ESPBase):
    created_at: Optional[datetime] = None
    home_id: int
    
    # Các trường trạng thái
    is_active: bool
    is_sensor: bool
    last_seen: Optional[datetime] = None

    # Danh sách thiết bị con
    devices: List[Device] = []

    class Config:
        from_attributes = True

# Schema dùng để đổi tên ESP
class ESPRenameSchema(BaseModel):
    name: str

# ============================
# 3. SCHEMAS CHO HOME
# ============================
class HomeBase(BaseModel):
    name: str

class HomeCreate(HomeBase):
    owner_id: int  # [QUAN TRỌNG] User tạo nhà phải truyền ID của mình vào
    pass

class Home(HomeBase):
    id: int
    created_at: Optional[datetime] = None
    esps: List[ESP] = []

    class Config:
        from_attributes = True

# ============================
# 4. SCHEMAS CHO USER
# ============================
class UserBase(BaseModel):
    username: str
    email: Optional[EmailStr] = None
    display_name: Optional[str] = None

class UserCreate(UserBase):
    password: str 

class User(UserBase):
    id: int
    created_at: Optional[datetime] = None
    
    # Danh sách nhà mà user sở hữu
    homes: List[Home] = [] 

    class Config:
        from_attributes = True

class LoginSchema(BaseModel):
    username: str
    password: str

# ============================
# 5. SCHEMA PHỤ TRỢ & CONTROL
# ============================
# (Schema này có thể giữ lại để dùng cho tương lai nếu muốn chuyển quyền chủ nhà)
class AssignHome(BaseModel):
    user_id: int
    home_id: int

class ControlPayload(BaseModel):
    device_name: str 
    state: str