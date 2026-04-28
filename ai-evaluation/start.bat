@echo off
chcp 65001 >nul 2>&1
echo ============================================
echo   AI应用能力评价系统 启动脚本
echo ============================================
echo.

cd /d "%~dp0"

echo 正在安装依赖...
pip install -r requirements.txt -q

echo 正在启动服务...
echo.
echo 主管登录账号: admin
echo 主管初始密码: admin123
echo.

for /f "tokens=2 delims=:" %%a in ('ipconfig ^| findstr /c:"IPv4"') do (
    set IP=%%a
    goto :found
)
:found
set IP=%IP: =%

echo ============================================
echo   请在浏览器访问以下地址：
echo.
echo   主管本机: http://localhost:5000
echo   局域网:  http://%IP%:5000
echo.
echo   将局域网地址发给员工即可
echo ============================================
echo.

python app.py