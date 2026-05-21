import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# 项目根目录（backend的上级目录）
PROJECT_ROOT = os.path.dirname(BASE_DIR)

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'your-secret-key-here'
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or f'sqlite:///{os.path.join(BASE_DIR, "app.db")}'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # CORS配置
    CORS_ORIGINS = ["http://localhost", "http://127.0.0.1", "http://localhost:5000", "null", "file://"]
    
    # SocketIO配置
    SOCKETIO_ASYNC_MODE = 'threading'
    
    # 任务调度器配置
    MAX_WORKERS = 10
    DEFAULT_PRIORITY = 5
    
    # 静态文件路径
    STATIC_FOLDER = os.path.join(PROJECT_ROOT, 'web')
