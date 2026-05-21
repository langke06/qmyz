# 青马易站 - Web前端系统

基于现有 `qm_auto.py` 核心答题逻辑构建的可视化前端系统。

## 功能特性

- ✅ **智能答题** - 基于题库的自动答题功能
- ✅ **进度跟踪** - 实时查看答题进度和准确率
- ✅ **多线程支持** - 同时处理多个答题任务
- ✅ **数据统计** - 详细的答题统计和日志记录
- ✅ **任务管理** - 暂停、恢复、停止任务控制
- ✅ **批量任务** - 一键创建多个课程答题任务

## 技术架构

### 前端
- Vue 3 (CDN)
- Element Plus (CDN)
- Axios (CDN)
- Socket.IO Client (CDN)

### 后端
- Flask
- Flask-SocketIO
- SQLite
- 多线程任务调度

## 目录结构

```
QMYZ/
├── backend/              # Flask后端
│   ├── app/
│   │   ├── routes/       # API路由
│   │   ├── services/     # 业务逻辑
│   │   └── models/       # 数据模型
│   ├── config.py         # 配置文件
│   ├── requirements.txt  # 依赖列表
│   └── run.py           # 启动脚本
│
├── web/                 # 前端HTML页面
│   ├── index.html       # 首页
│   ├── login.html       # 登录页面
│   ├── answer.html      # 答题页面
│   ├── tasks.html       # 任务监控
│   ├── batch.html       # 批量任务
│   ├── css/
│   │   └── style.css    # 自定义样式
│   └── js/
│       ├── api.js       # API封装
│       ├── socket.js    # WebSocket封装
│       └── utils.js     # 工具函数
│
├── qm_utils/            # 现有核心逻辑
│   ├── qm.py
│   └── qm_tools.py
│
├── qmyz/                # 题库数据
│   └── *.csv
│
└── start_server.bat     # Windows启动脚本
```

## 快速开始

### 1. 安装依赖

```bash
cd backend
pip install -r requirements.txt
```

### 2. 启动服务

**Windows:**
```bash
start_server.bat
```

**手动启动:**
```bash
cd backend
python run.py
```

### 3. 访问系统

- 后端API: http://localhost:5000
- 前端页面: 直接打开 `web/index.html`

## 使用说明

### 1. 登录获取课程

1. 打开 `web/login.html`
2. 输入登录URL（从浏览器复制）
3. 点击"获取课程列表"
4. 选择有题库的课程（绿色标记）

### 2. 开始答题

1. 配置答题数量（0=无限）
2. 设置目标准确率
3. 选择答题模式（自动/手动）
4. 点击"开始单任务答题"

### 3. 监控任务

1. 打开 `web/tasks.html`
2. 查看所有任务的进度
3. 可以暂停、恢复或停止任务
4. 点击查看详情查看日志

### 4. 批量任务

1. 打开 `web/batch.html`
2. 选择多个课程
3. 配置每课程答题数
4. 点击"开始批量任务"
5. 系统会自动创建多个答题任务

## API接口

### 认证
- `POST /api/auth/get-courses` - 获取课程列表

### 答题
- `POST /api/answer/start` - 开始答题
- `POST /api/answer/pause/<task_id>` - 暂停答题
- `POST /api/answer/resume/<task_id>` - 恢复答题
- `POST /api/answer/stop/<task_id>` - 停止答题

### 任务
- `GET /api/tasks` - 获取任务列表
- `GET /api/tasks/<task_id>` - 获取任务详情
- `DELETE /api/tasks/<task_id>` - 删除任务
- `POST /api/tasks/batch` - 创建批量任务
- `POST /api/tasks/pause-all` - 暂停全部
- `POST /api/tasks/resume-all` - 恢复全部
- `POST /api/tasks/stop-all` - 停止全部

### 日志
- `GET /api/logs/<task_id>` - 获取任务日志

## 注意事项

1. 确保题库文件放在 `qmyz/` 目录下，命名为 `{courseId}.csv`
2. 首次使用需要安装Python依赖
3. 后端服务默认运行在 5000 端口
4. 前端页面可以直接用浏览器打开，无需构建

## 技术细节

### 线程安全
- 使用 `threading.Lock()` 保护共享资源
- 使用 `threading.Event()` 实现暂停/恢复控制

### 实时通信
- WebSocket用于实时推送答题状态
- REST API用于配置和控制操作

### 数据持久化
- SQLite存储任务和日志
- 定期自动保存任务状态

## 许可证

本项目仅供学习交流使用。
