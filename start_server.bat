@echo off
chcp 65001 >nul
echo ==========================================
echo 青马易站 - Web服务启动器
echo ==========================================
echo.

REM 检查Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未找到Python，请确保Python已安装并添加到环境变量
    pause
    exit /b 1
)

echo [1/3] 检查Python环境... 完成

REM 安装依赖
echo [2/3] 检查并安装依赖...
cd /d "%~dp0\backend"
pip install -r requirements.txt -q
if errorlevel 1 (
    echo [错误] 依赖安装失败
    pause
    exit /b 1
)
echo [2/3] 依赖检查完成

REM 启动服务
echo [3/3] 启动Web服务...
echo.
echo ==========================================
echo 服务启动成功！
echo 访问地址: http://localhost:5000
echo 前端页面: %~dp0web\index.html
echo ==========================================
echo 按Ctrl+C停止服务
echo.

python run.py

pause
