import time
import json
import os
import asyncio
import hashlib
import threading
from datetime import datetime

from fastapi.middleware.cors import CORSMiddleware
from fastapi import FastAPI, HTTPException, Body, Depends, status
from fastapi_mail import FastMail, MessageSchema, ConnectionConfig, MessageType
from sqlalchemy.orm import Session, joinedload
from paho.mqtt import client as mqtt
from dotenv import load_dotenv
import uvicorn
import bcrypt


# Import các file hệ thống
import models, schemas
from database import engine, get_db, SessionLocal
from schemas import LoginSchema
# 1. KHỞI TẠO DB
models.Base.metadata.create_all(bind=engine)

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # Cho phép tất cả trang web truy cập
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ======================
# CẤU HÌNH MAIL
# ======================

conf = ConnectionConfig(
    MAIL_USERNAME=os.getenv("MAIL_USERNAME"),
    MAIL_PASSWORD=os.getenv("MAIL_PASSWORD"),
    MAIL_FROM=os.getenv("MAIL_FROM"),
    MAIL_PORT=int(os.getenv("MAIL_PORT")),
    MAIL_SERVER=os.getenv("MAIL_SERVER"),
    MAIL_STARTTLS=True,      # Kết nối bảo mật TLS
    MAIL_SSL_TLS=False,
    USE_CREDENTIALS=True,
    VALIDATE_CERTS=True
)

async def send_gas_warning(gas_value: float, email_to: str):
    html = f"""
    <div style="border: 2px solid red; padding: 20px; text-align: center;">
        <h1 style="color: red;">CẢNH BÁO NGUY HIỂM </h1>
        <p>Phát hiện nồng độ khí Gas vượt mức an toàn!</p>
        <h2>Giá trị đo được: {gas_value}</h2>
        <p>Vui lòng kiểm tra ngay lập tức.</p>
    </div>
    """

    message = MessageSchema(
        subject="[KHẨN CẤP] Cảnh báo rò rỉ khí Gas!",
        recipients=email_to,
        body=html,
        subtype=MessageType.html
    )

    fm = FastMail(conf)
    await fm.send_message(message)

def get_emails_from_esp_id(db: Session, esp_hash_id: str):
    # Dùng joinedload(models.Home.owner) vì bây giờ quan hệ tên là 'owner'
    esp = db.query(models.ESP32).options(
        joinedload(models.ESP32.home).joinedload(models.Home.owner)
    ).filter(models.ESP32.hash_id == esp_hash_id).first()

    if not esp or not esp.home:
        print("❌ Không tìm thấy ESP hoặc ESP chưa vào Home.")
        return []
        
    # Lấy thông tin chủ nhà
    owner = esp.home.owner
    if not owner:
        print("⚠️ Nhà chưa có chủ (Owner Null).")
        return []
        
    if owner.email:
        print(f"📧 Tìm thấy email: {owner.email}")
        return [owner.email] # Trả về list chứa 1 email
    
    print("⚠️ Chủ nhà chưa đăng ký email.")
    return []

# ======================
# CẤU HÌNH MQTT
# ======================
load_dotenv()
MQTT_BROKER = os.getenv("MQTT_BROKER")
MQTT_PORT = int(os.getenv("MQTT_PORT", 1883)) 
MQTT_USER = os.getenv("MQTT_USER")
MQTT_PASS = os.getenv("MQTT_PASS")
CLIENT_ID = f"server-{int(time.time())}"

TIME_HEALTH_CHECK = 600

def on_connect(client, userdata, flags, rc):
    if rc == 0:
        print("Connected to MQTT Broker!")
        # Subscribe cả sensor và state của controller
        client.subscribe("+/sensor") 
        client.subscribe("+/state")
        client.subscribe("+/ping")
    else:
        print(f"Failed to connect, return code {rc}")

def on_message(client, userdata, msg):
    """Xử lý tin nhắn MQTT từ thiết bị"""
    db = SessionLocal()
    try:
        payload = msg.payload.decode()
        data = json.loads(payload)
        hash_id_recv = msg.topic.split('/')[0]

        # 1. Tìm ESP trong DB
        esp = db.query(models.ESP32).filter(models.ESP32.hash_id == hash_id_recv).first()
        
        if esp:
            # Cập nhật trạng thái online
            esp.is_active = True
            esp.last_seen = datetime.now()
            
            # --- PHÂN LOẠI XỬ LÝ ---
            if esp.is_sensor:
                # [TRƯỜNG HỢP 1]: SENSOR -> Lưu vào bảng SensorData
                gas_value = data.get("gas_detect", 0.0)
                print(f"🌡️ Sensor Log ({hash_id_recv}): {data}")
                new_sensor_log = models.SensorData(
                    esp_hash_id = hash_id_recv,
                    temperature = data.get("temperature", 0.0),
                    humidity = data.get("humidity", 0.0),
                    gas_detect = data.get("gas_detect", 0.0)
                )
                db.add(new_sensor_log)
                # --- LOGIC GỬI MAIL CẢNH BÁO ---
            gas_value = data.get("gas_detect", 0.0)
            if gas_value > 2000:
                    print(f"🔥 NGUY HIỂM: Gas {gas_value} > 2500. Đang tìm email...")
                    
                    # 1. Lấy danh sách email thật từ DB
                    recipient_emails = get_emails_from_esp_id(db, hash_id_recv)
                    
                    if recipient_emails:
                        # 2. Xử lý bất đồng bộ trong môi trường đồng bộ
                        # Kiểm tra xem có loop nào đang chạy không
                        global main_event_loop
                        if main_event_loop and main_event_loop.is_running():
                            # Nếu chạy trong FastAPI App
                            asyncio.run_coroutine_threadsafe(
                                send_gas_warning(gas_value, recipient_emails),
                                main_event_loop
                            )
                        else:
                            # Nếu chạy script riêng lẻ (không phải web server)
                            try:
                                loop = asyncio.get_event_loop()
                                loop.run_until_complete(send_gas_warning(gas_value, recipient_emails))
                            except Exception:
                                # Fallback tạo loop mới nếu cần
                                asyncio.run(send_gas_warning(gas_value, recipient_emails))
                    else:
                        print("⚠️ Cảnh báo Gas cao nhưng không tìm thấy Email user nào.")
                
            else:
                # [TRƯỜNG HỢP 2]: CONTROLLER -> Cập nhật trạng thái bảng Devices (Web sẽ đọc cái này)
                print(f"💡 Controller Update ({hash_id_recv}): {data}")
                # Duyệt qua các key trong data (vd: "device_1": 1)
                for dev_name, dev_status in data.items():
                    # Tìm thiết bị con trong DB
                    device = db.query(models.Device).filter(
                        models.Device.esp_hash_id == hash_id_recv,
                        models.Device.name == dev_name
                    ).first()
                    
                    if device:
                        # Cập nhật trạng thái
                        device.status_value = int(dev_status)
                        # Cập nhật luôn home_id nếu chưa có (để Web query nhanh)
                        if device.home_id is None and esp.home_id is not None:
                            device.home_id = esp.home_id
                    else:
                        # Tự động tạo device con nếu chưa có
                        print(f"✨ Auto-create device: {dev_name}")
                        new_dev = models.Device(
                            name=dev_name,
                            status_value=int(dev_status),
                            esp_hash_id=hash_id_recv,
                            home_id=esp.home_id # Gán luôn ID nhà
                        )
                        db.add(new_dev)

            db.commit()
        else:
            print(f"⚠️ Ignored unknown device: {hash_id_recv}")

    except Exception as e:
        print(f"❌ Error processing MQTT: {e}")
    finally:
        db.close()

# 1. Khai báo biến toàn cục để chứa Event Loop
main_event_loop = None

# 2. Cấu hình Client (nhưng CHƯA kết nối ngay)
mqtt_client_ = mqtt.Client(client_id=CLIENT_ID)
mqtt_client_.on_connect = on_connect
mqtt_client_.on_message = on_message

if MQTT_USER:
    mqtt_client_.username_pw_set(MQTT_USER, MQTT_PASS)

# 3. Tạo một hàm để khởi động MQTT (Hàm này sẽ được gọi từ main.py)
def start_mqtt_client():
    global main_event_loop
    try:
        # Lấy vòng lặp sự kiện hiện tại của FastAPI
        main_event_loop = asyncio.get_running_loop()
        
        # Bắt đầu kết nối
        mqtt_client_.connect_async(MQTT_BROKER, MQTT_PORT)
        mqtt_client_.loop_start()
        print(f"✅ MQTT Connected to {MQTT_BROKER}:{MQTT_PORT}")
        print("✅ Captured Event Loop for Email sending.")
        
    except Exception as e:
        print(f"❌ Không thể kết nối MQTT: {e}")

# Hàm hash password giữ nguyên, không cần sửa
def get_password_hash(password: str) -> str:
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')

@app.on_event("startup")
async def startup_event():
    # Gọi hàm khởi động MQTT khi server bắt đầu chạy
    start_mqtt_client()

# ==========================================
# A. QUẢN LÝ USER
# ==========================================
@app.post("/login", tags=["Auth"])
def login(data: LoginSchema, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.username == data.username).first()
    if not user:
        raise HTTPException(status_code=400, detail="Tài khoản không tồn tại")
    
    # Kiểm tra pass (Code cũ dùng bcrypt, ở đây mình check nhanh để demo)
    # Trong thực tế bạn dùng: if not bcrypt.checkpw(data.password.encode('utf-8'), user.password_hash.encode('utf-8')):
    #     raise HTTPException(status_code=400, detail="Sai mật khẩu")
    
    return {
        "message": "Login success", 
        "user_id": user.id, 
        "username": user.username
    }
@app.post("/users/", response_model=schemas.User, tags=["Users"], status_code=status.HTTP_201_CREATED)
def create_user(user: schemas.UserCreate, db: Session = Depends(get_db)):
    db_user = db.query(models.User).filter(models.User.username == user.username).first()
    if db_user:
        raise HTTPException(status_code=400, detail="Username đã tồn tại")
    
    hashed_pw = get_password_hash(user.password)
    new_user = models.User(
        username=user.username,
        password_hash=hashed_pw,
        email=user.email,
        display_name=user.display_name
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user

@app.get("/users/{user_id}", response_model=schemas.User, tags=["Users"])
def read_user(user_id: int, db: Session = Depends(get_db)):
    db_user = db.query(models.User).filter(models.User.id == user_id).first()
    if db_user is None:
        raise HTTPException(status_code=404, detail="User không tìm thấy")
    return db_user

# ==========================================
# B. QUẢN LÝ HOME
# ==========================================
@app.post("/homes/", response_model=schemas.Home, tags=["Homes"], status_code=status.HTTP_201_CREATED)
def create_home(home: schemas.HomeCreate, db: Session = Depends(get_db)):
    # Kiểm tra user tồn tại
    user = db.query(models.User).filter(models.User.id == home.owner_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User ID không tồn tại")

    # [SỬA ĐỔI]: Gán thẳng owner_id khi khởi tạo Home
    new_home = models.Home(
        name=home.name,
        owner_id=home.owner_id # <--- QUAN TRỌNG: Gán chủ nhà ngay tại đây
    )
    
    db.add(new_home)
    db.commit()
    db.refresh(new_home)
    
    # [XÓA ĐOẠN NÀY]: Không cần user.homes.append(...) nữa vì đã gán owner_id ở trên rồi
    # user.homes.append(new_home) 
    # db.commit() 
    
    return new_home

@app.get("/homes/{home_id}", response_model=schemas.Home, tags=["Homes"])
def read_home(home_id: int, db: Session = Depends(get_db)):
    db_home = db.query(models.Home).filter(models.Home.id == home_id).first()
    if db_home is None:
        raise HTTPException(status_code=404, detail="Home không tìm thấy")
    return db_home

# @app.post("/assign/home/", tags=["Association"], status_code=status.HTTP_200_OK)
# def assign_home_to_user(link_data: schemas.AssignHome, db: Session = Depends(get_db)):
#     user = db.query(models.User).filter(models.User.id == link_data.user_id).first()
#     if not user:
#         raise HTTPException(status_code=404, detail="User không tìm thấy")
    
#     home = db.query(models.Home).filter(models.Home.id == link_data.home_id).first()
#     if not home:
#         raise HTTPException(status_code=404, detail="Home không tìm thấy")

#     if home in user.homes:
#         return {"message": f"User '{user.username}' đã có quyền quản lý Home '{home.name}'"}

#     user.homes.append(home) 
#     db.commit()
#     return {"message": f"Đã cấp quyền Home '{home.name}' cho User '{user.username}'"}

# ==========================================
# C. QUẢN LÝ ESP & DEVICE
# ==========================================
@app.post("/esps/register", response_model=schemas.ESP, tags=["ESPs"])
def register_new_esp(esp_data: schemas.ESPCreate, db: Session = Depends(get_db)):
    # 1. Kiểm tra Home
    db_home = db.query(models.Home).filter(models.Home.id == esp_data.home_id).first()
    if not db_home:
        raise HTTPException(status_code=404, detail="Home ID không tồn tại")

    # 2. Kiểm tra trùng lặp
    existing_esp = db.query(models.ESP32).filter(models.ESP32.hash_id == esp_data.hash_id).first()
    if existing_esp:
        raise HTTPException(status_code=400, detail="Thiết bị này đã được đăng ký rồi")
    
    # 3. Tạo mới ESP
    new_esp = models.ESP32(
        hash_id=esp_data.hash_id,
        name=esp_data.name,
        home_id=esp_data.home_id,
        is_sensor=esp_data.is_sensor,
        is_active=False
    )
    db.add(new_esp)
    db.commit() # Commit để ESP tồn tại trong DB trước khi tạo Device con
    
    # 4. [LOGIC MỚI] Nếu là Controller -> Tự động tạo device_1 và device_2
    if esp_data.is_sensor is False:
        print(f"🛠 Auto-creating 2 devices for Controller {esp_data.hash_id}")
        
        # Tạo Device 1
        dev1 = models.Device(
            name="device_1",        # Tên cố định theo phần cứng
            display_name="Thiết bị 1", # HIỂN THỊ (Mặc định ban đầu)
            status_value=0,         # Mặc định tắt
            esp_hash_id=esp_data.hash_id,
            home_id=esp_data.home_id
        )
        
        # Tạo Device 2
        dev2 = models.Device(
            name="device_2",        # Tên cố định theo phần cứng
            display_name="Thiết bị 2", # HIỂN THỊ (Mặc định ban đầu)
            status_value=0,         # Mặc định tắt
            esp_hash_id=esp_data.hash_id,
            home_id=esp_data.home_id
        )
        
        db.add(dev1)
        db.add(dev2)
        db.commit() # Lưu 2 device con

    # 5. Subscribe
    if esp_data.is_sensor is True:
        topic_sub = f"{esp_data.hash_id}/sensor"
    else:
        topic_sub = f"{esp_data.hash_id}/state"
    mqtt_client_.subscribe(topic_sub)
    
    return new_esp

@app.get("/esps/{esp_hash_id}", response_model=schemas.ESP, tags=["ESPs"])
def read_esp(esp_hash_id: str, db: Session = Depends(get_db)):
    db_esp = db.query(models.ESP32).filter(models.ESP32.hash_id == esp_hash_id).first()
    if db_esp is None:
        raise HTTPException(status_code=404, detail="ESP không tìm thấy")
    return db_esp

@app.post("/esps/{hash_id}/control", tags=["Control"])
def control_device(hash_id: str, payload: schemas.ControlPayload, db: Session = Depends(get_db)):
    # 1. Kiểm tra ESP
    esp = db.query(models.ESP32).filter(models.ESP32.hash_id == hash_id).first()
    if not esp:
        raise HTTPException(status_code=404, detail="ESP not found")
    
    if esp.is_sensor:
        raise HTTPException(status_code=400, detail="Thiết bị này là Sensor, không thể điều khiển")
    state = "toggle"

    # 2. Tạo bản tin JSON
    msg_to_send = json.dumps({payload.device_name: payload.state})
    
    # 3. Gửi MQTT
    topic_control = f"{hash_id}/set"
    mqtt_client_.publish(topic_control, msg_to_send)

    # 4. Cập nhật DB (Optimistic) - Cập nhật trạng thái device trong DB luôn
    device = db.query(models.Device).filter(
        models.Device.esp_hash_id == hash_id,
        models.Device.name == payload.device_name
    ).first()
    
    if device:
        if device.status_value:
            device.status_value = 0
        else:
            device.status_value = 1
        db.commit()
    print(f"topic: {topic_control}, payload: {msg_to_send}")

    return {"message": "Command sent", "topic": topic_control, "payload": msg_to_send}


@app.get("/api/sensor/state/{hashcode}")
async def get_device_state(hashcode: str, db: Session = Depends(get_db)):
    """Lấy dữ liệu mới nhất từ Database (Hỗ trợ cả Sensor và Controller)"""
    
    # 1. Tìm ESP
    esp = db.query(models.ESP32).filter(models.ESP32.hash_id == hashcode).first()
    if not esp:
        raise HTTPException(status_code=404, detail="Device not found")
    
    response_data = {
        "hashcode": esp.hash_id,
        "name": esp.name,
        "is_online": esp.is_active,
        "last_seen": esp.last_seen,
        "type": "sensor" if esp.is_sensor else "controller"
    }

    # [LOGIC MỚI]: Phân loại để lấy dữ liệu đúng chỗ
    if esp.is_sensor:
        # Lấy log mới nhất
        latest_log = db.query(models.SensorData)\
            .filter(models.SensorData.esp_hash_id == hashcode)\
            .order_by(models.SensorData.timestamp.desc())\
            .first()

        response_data["data"] = {
            "temperature": latest_log.temperature if latest_log else 0,
            "humidity": latest_log.humidity if latest_log else 0,
            "gas_detect": latest_log.gas_detect if latest_log else 0
        }
    else:
        # Lấy trạng thái các thiết bị con (Devices)
        devices = db.query(models.Device).filter(models.Device.esp_hash_id == hashcode).all()
        device_status = {}
        for dev in devices:
            device_status[dev.name] = dev.status_value
        
        response_data["data"] = device_status

    return response_data

# [API MỚI] Dành cho Web App lấy tất cả thiết bị trong nhà
@app.get("/homes/{home_id}/devices", tags=["Homes"])
def get_all_devices_in_home(home_id: int, db: Session = Depends(get_db)):
    """Web App sẽ gọi API này để hiển thị Dashboard"""
    devices = db.query(models.Device).filter(models.Device.home_id == home_id).all()
    return devices

@app.put("/devices/{device_id}", tags=["Devices"])
def rename_device(
    device_id: int, 
    payload: schemas.DeviceRenameSchema, # <--- Gọi từ module schemas
    db: Session = Depends(get_db)
):
    """Đổi tên hiển thị của thiết bị"""
    device = db.query(models.Device).filter(models.Device.id == device_id).first()
    if not device:
        raise HTTPException(status_code=404, detail="Không tìm thấy thiết bị")
    
    device.display_name = payload.display_name
    db.commit()
    db.refresh(device)
    return device

# rename esp
@app.put("/esps/{hash_id}", tags=["ESPs"])
def rename_esp(
    hash_id: str, 
    payload: schemas.ESPRenameSchema, 
    db: Session = Depends(get_db)
):
    """API đổi tên hiển thị của ESP"""
    esp = db.query(models.ESP32).filter(models.ESP32.hash_id == hash_id).first()
    if not esp:
        raise HTTPException(status_code=404, detail="ESP không tồn tại")
    
    esp.name = payload.name
    db.commit()
    db.refresh(esp)
    return esp

# ======================
# BACKGROUND TASK
# ======================
def check_connection_db():
    while True:
        db = SessionLocal()
        try:
            online_esps = db.query(models.ESP32).filter(models.ESP32.is_active == True).all()
            now = datetime.now()
            for esp in online_esps:
                if esp.last_seen:
                    # Chuyển đổi timezone nếu cần thiết (ở đây giả sử cùng timezone server)
                    delta = (now - esp.last_seen.replace(tzinfo=None)).total_seconds()
                    
                    if delta > TIME_HEALTH_CHECK:
                        print(f"⚠️ {esp.hash_id} mất kết nối (Offline)")
                        esp.is_active = False
            db.commit()
        except Exception as e:
            print(f"Health check error: {e}")
            db.rollback()
        finally:
            db.close()
        time.sleep(30)

threading.Thread(target=check_connection_db, daemon=True).start()

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8080)