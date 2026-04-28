#!/bin/bash
# PythonAnywhere 一键部署脚本
# 在 PythonAnywhere Bash 终端中执行：cd ~/ai-evaluation && bash deploy.sh

echo "===== AI应用能力评价系统 部署脚本 ====="

# 1. 创建 data 目录
mkdir -p data

# 2. 创建虚拟环境并安装依赖
echo "[1/3] 创建虚拟环境..."
mkvirtualenv ai-eval --python=python3.12 2>/dev/null || workon ai-eval

echo "[2/3] 安装依赖..."
pip install flask werkzeug

# 3. 初始化数据库
echo "[3/3] 初始化数据库..."
python -c "
import os, sys
sys.path.insert(0, '.')
os.environ['EVAL_DB_PATH'] = os.path.join(os.path.abspath('.'), 'data', 'eval.db')
import database as db
db.init_db()
print('数据库初始化完成')
"

echo ""
echo "===== 部署完成！===== "
echo ""
echo "接下来请在 PythonAnywhere Web 页面手动配置："
echo ""
echo "1. 打开 https://www.pythonanywhere.com/user/$PA_USER/web_apps/"
echo "2. 点击 'Add a new web app'"
echo "3. 选择你的域名 → Manual configuration → Python 3.12"
echo "4. 设置以下参数："
echo "   - Source code:    /home/$PA_USER/ai-evaluation"
echo "   - Working directory: /home/$PA_USER/ai-evaluation"
echo "   - Virtualenv:     /home/$PA_USER/.virtualenvs/ai-eval"
echo ""
echo "5. 编辑 WSGI file，将内容替换为 wsgi.py 的内容（见下方）"
echo ""
echo "6. 设置 Static files："
echo "   - URL: /static/  →  Directory: /home/$PA_USER/ai-evaluation/static"
echo ""
echo "7. 点击 Reload 按钮"
echo ""
echo "完成后访问: https://$PA_USER.pythonanywhere.com"