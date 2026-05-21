from flask import Flask, send_from_directory
from flask_socketio import SocketIO
from flask_cors import CORS
from config import Config
import os

socketio = SocketIO(cors_allowed_origins="*")

def create_app(config_class=Config):
    # 使用静态文件夹配置
    static_folder = getattr(config_class, 'STATIC_FOLDER', None)
    app = Flask(__name__, static_folder=static_folder, static_url_path='')
    app.config.from_object(config_class)
    
    # 启用CORS
    CORS(app, origins="*")
    
    # 初始化SocketIO
    socketio.init_app(app, async_mode=config_class.SOCKETIO_ASYNC_MODE)
    
    # 注册蓝图
    from app.routes.auth import bp as auth_bp
    from app.routes.answer import bp as answer_bp
    from app.routes.tasks import bp as tasks_bp
    from app.routes.logs import bp as logs_bp
    from app.routes.collector import bp as collector_bp
    
    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(answer_bp, url_prefix='/api/answer')
    app.register_blueprint(tasks_bp, url_prefix='/api/tasks')
    app.register_blueprint(logs_bp, url_prefix='/api/logs')
    app.register_blueprint(collector_bp, url_prefix='/api/collect')
    
    # 初始化数据库
    from app.models.task import init_db
    init_db()
    
    # 根路由 - 返回首页
    @app.route('/')
    def index():
        return send_from_directory(static_folder, 'index.html')
    
    # 页面路由
    @app.route('/<path:path>')
    def serve_page(path):
        # 如果是API请求，返回404
        if path.startswith('api/'):
            return {'error': 'Not found'}, 404
        # 尝试返回静态文件
        file_path = os.path.join(static_folder, path)
        if os.path.exists(file_path) and os.path.isfile(file_path):
            return send_from_directory(static_folder, path)
        # 否则返回index.html（支持前端路由）
        return send_from_directory(static_folder, 'index.html')
    
    return app
