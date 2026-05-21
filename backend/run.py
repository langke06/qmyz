import sys
import os

# 添加项目根目录到Python路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app, socketio
from config import Config

app = create_app(Config)

if __name__ == '__main__':
    print("=" * 50)
    print("青马易站 - Web服务启动中...")
    print("=" * 50)
    print(f"API地址: http://localhost:5000")
    print(f"WebSocket: ws://localhost:5000")
    print("=" * 50)
    
    socketio.run(app, host='0.0.0.0', port=5000, debug=True, allow_unsafe_werkzeug=True)
