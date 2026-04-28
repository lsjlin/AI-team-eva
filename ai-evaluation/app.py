from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash
from functools import wraps
import database as db

app = Flask(__name__)
app.secret_key = 'ai-eval-secret-key-2024'

# ===== Evaluation Criteria =====
CRITERIA = {
    'common': [
        {'id': 'c1', 'name': 'AI工具使用情况', 'max': 10, 'weight': '10分',
         'levels': [
             {'range': '9-10分', 'label': '优秀', 'desc': '精准适配2款及以上专业AI工具，熟练掌握核心功能，高度匹配工作场景'},
             {'range': '7-8分', 'label': '良好', 'desc': '熟练使用1-2款基础AI工具，掌握核心操作，满足日常辅助需求'},
             {'range': '5-6分', 'label': '合格', 'desc': '仅使用单一通用AI工具，操作不够熟练，适配度一般'},
             {'range': '0-4分', 'label': '待改进', 'desc': '仅偶尔临时使用，无针对性选型，操作生疏'}
         ]},
        {'id': 'c2', 'name': '实际问题解决成效', 'max': 10, 'weight': '10分',
         'levels': [
             {'range': '9-10分', 'label': '优秀', 'desc': '精准解决岗位核心痛点，大幅减少重复工作，显著提升效率或质量'},
             {'range': '7-8分', 'label': '良好', 'desc': '解决部分基础问题，一定程度优化流程、缩短耗时'},
             {'range': '5-6分', 'label': '合格', 'desc': '仅完成简单辅助性工作，未解决痛点，赋能微弱'},
             {'range': '0-4分', 'label': '待改进', 'desc': '仅无意义对话，未解决任何工作问题'}
         ]},
        {'id': 'c3', 'name': '核心能力沉淀情况', 'max': 15, 'weight': '15分【核心指标】',
         'levels': [
             {'range': '13-15分', 'label': '优秀', 'desc': '固化专属AI技能，整理标准化提示词库，搭建完整SOP，可复用传承'},
             {'range': '10-12分', 'label': '良好', 'desc': '初步整理常用提示词，形成简单技巧，有沉淀意识但无完整SOP'},
             {'range': '6-9分', 'label': '合格', 'desc': '无固化提示词，仅零散记录少量心得，无可复用技能'},
             {'range': '0-5分', 'label': '待改进', 'desc': '完全无沉淀，仅临时对话，无可复用成果'}
         ]},
        {'id': 'c4', 'name': '后续应用规划合理性', 'max': 5, 'weight': '5分',
         'levels': [
             {'range': '4-5分', 'label': '优秀', 'desc': '制定贴合岗位的进阶计划，明确技能提升、提示词完善、SOP优化的目标和步骤'},
             {'range': '3分', 'label': '良好', 'desc': '有基础提升计划，方向贴合但不够具体'},
             {'range': '2分', 'label': '合格', 'desc': '仅有模糊想法，无明确执行方向'},
             {'range': '0-1分', 'label': '待改进', 'desc': '无任何提升计划，对AI赋能无规划'}
         ]}
    ],
    'backend': [
        {'id': 'b1', 'name': '代码开发与优化', 'max': 20, 'weight': '20分',
         'levels': [
             {'range': '18-20分', 'label': '优秀', 'desc': 'AI辅助生成业务代码、接口脚本、数据库代码熟练度高，代码质量与bug率优化效果显著'},
             {'range': '14-17分', 'label': '良好', 'desc': '能借助AI完成大部分开发任务，代码质量有明显提升'},
             {'range': '10-13分', 'label': '合格', 'desc': '仅能完成简单代码生成，质量提升有限'},
             {'range': '0-9分', 'label': '待改进', 'desc': 'AI辅助代码开发效果差，未形成有效工作模式'}
         ]},
        {'id': 'b2', 'name': '问题排查与调试', 'max': 15, 'weight': '15分',
         'levels': [
             {'range': '13-15分', 'label': '优秀', 'desc': '借助AI精准定位bug、分析接口异常、解决运维问题，效率大幅提升'},
             {'range': '10-12分', 'label': '良好', 'desc': '能借助AI排查常见问题，效率有一定提升'},
             {'range': '6-9分', 'label': '合格', 'desc': '仅能排查简单问题，效率提升不明显'},
             {'range': '0-5分', 'label': '待改进', 'desc': 'AI排查问题效果差，几乎无实际帮助'}
         ]},
        {'id': 'b3', 'name': '技术文档沉淀', 'max': 15, 'weight': '15分',
         'levels': [
             {'range': '13-15分', 'label': '优秀', 'desc': 'AI辅助撰写接口文档、开发规范、技术方案完整，提示词沉淀完善'},
             {'range': '10-12分', 'label': '良好', 'desc': '能产出基本文档，有提示词积累但不完善'},
             {'range': '6-9分', 'label': '合格', 'desc': '文档产出零散，无系统提示词沉淀'},
             {'range': '0-5分', 'label': '待改进', 'desc': '无文档沉淀，无提示词积累'}
         ]},
        {'id': 'b4', 'name': '流程化落地', 'max': 10, 'weight': '10分',
         'levels': [
             {'range': '9-10分', 'label': '优秀', 'desc': '将后端开发流程拆解为标准化SOP，AI完成重复性工作落地效果好'},
             {'range': '7-8分', 'label': '良好', 'desc': '有基本流程拆解，部分重复性工作可由AI完成'},
             {'range': '5-6分', 'label': '合格', 'desc': '流程拆解不完善，AI落地效果有限'},
             {'range': '0-4分', 'label': '待改进', 'desc': '无流程标准化，AI无法有效介入重复性工作'}
         ]}
    ],
    'frontend': [
        {'id': 'f1', 'name': '页面开发与样式实现', 'max': 20, 'weight': '20分',
         'levels': [
             {'range': '18-20分', 'label': '优秀', 'desc': 'AI辅助编写页面代码、样式代码、多端适配代码的效率与质量高'},
             {'range': '14-17分', 'label': '良好', 'desc': '能借助AI完成大部分页面开发任务，质量有明显提升'},
             {'range': '10-13分', 'label': '合格', 'desc': '仅能完成简单页面生成，质量提升有限'},
             {'range': '0-9分', 'label': '待改进', 'desc': 'AI辅助页面开发效果差'}
         ]},
        {'id': 'f2', 'name': '兼容性与交互优化', 'max': 15, 'weight': '15分',
         'levels': [
             {'range': '13-15分', 'label': '优秀', 'desc': '借助AI高效解决浏览器兼容、交互逻辑、动画效果等问题'},
             {'range': '10-12分', 'label': '良好', 'desc': '能借助AI解决常见兼容与交互问题'},
             {'range': '6-9分', 'label': '合格', 'desc': '仅能解决简单兼容问题'},
             {'range': '0-5分', 'label': '待改进', 'desc': 'AI辅助兼容与交互优化效果差'}
         ]},
        {'id': 'f3', 'name': '前端成果沉淀', 'max': 15, 'weight': '15分',
         'levels': [
             {'range': '13-15分', 'label': '优秀', 'desc': 'AI辅助整理组件库、开发规范、页面说明文档完善，提示词沉淀好'},
             {'range': '10-12分', 'label': '良好', 'desc': '有基本组件库和规范整理，提示词积累但不完善'},
             {'range': '6-9分', 'label': '合格', 'desc': '成果零散，无系统沉淀'},
             {'range': '0-5分', 'label': '待改进', 'desc': '无成果沉淀'}
         ]},
        {'id': 'f4', 'name': '流程化落地', 'max': 10, 'weight': '10分',
         'levels': [
             {'range': '9-10分', 'label': '优秀', 'desc': '搭建前端开发AI应用SOP，需求转代码标准化高效'},
             {'range': '7-8分', 'label': '良好', 'desc': '有基本SOP，部分需求可标准化处理'},
             {'range': '5-6分', 'label': '合格', 'desc': 'SOP不完善，标准化效果有限'},
             {'range': '0-4分', 'label': '待改进', 'desc': '无流程标准化'}
         ]}
    ],
    'product': [
        {'id': 'p1', 'name': '需求梳理与分析', 'max': 20, 'weight': '20分',
         'levels': [
             {'range': '18-20分', 'label': '优秀', 'desc': 'AI辅助拆解需求、梳理业务流程、输出需求清单精准度高'},
             {'range': '14-17分', 'label': '良好', 'desc': '能借助AI完成大部分需求梳理任务'},
             {'range': '10-13分', 'label': '合格', 'desc': '仅能完成简单需求辅助'},
             {'range': '0-9分', 'label': '待改进', 'desc': 'AI辅助需求梳理效果差'}
         ]},
        {'id': 'p2', 'name': '产品文档撰写', 'max': 15, 'weight': '15分',
         'levels': [
             {'range': '13-15分', 'label': '优秀', 'desc': 'AI辅助输出PRD文档、需求规格书、原型说明完整专业'},
             {'range': '10-12分', 'label': '良好', 'desc': '能产出基本产品文档'},
             {'range': '6-9分', 'label': '合格', 'desc': '文档产出零散不完整'},
             {'range': '0-5分', 'label': '待改进', 'desc': '无有效文档产出'}
         ]},
        {'id': 'p3', 'name': '产品流程优化', 'max': 15, 'weight': '15分',
         'levels': [
             {'range': '13-15分', 'label': '优秀', 'desc': '借助AI优化业务流程、梳理迭代逻辑，提示词沉淀完善'},
             {'range': '10-12分', 'label': '良好', 'desc': '有基本流程优化，有提示词积累'},
             {'range': '6-9分', 'label': '合格', 'desc': '流程优化效果有限'},
             {'range': '0-5分', 'label': '待改进', 'desc': '无流程优化效果'}
         ]},
        {'id': 'p4', 'name': '流程化落地', 'max': 10, 'weight': '10分',
         'levels': [
             {'range': '9-10分', 'label': '优秀', 'desc': '搭建产品工作AI应用SOP，需求处理和文档输出标准化'},
             {'range': '7-8分', 'label': '良好', 'desc': '有基本SOP，部分流程可标准化'},
             {'range': '5-6分', 'label': '合格', 'desc': 'SOP不完善'},
             {'range': '0-4分', 'label': '待改进', 'desc': '无流程标准化'}
         ]}
    ]
}

ROLE_MAP = {'backend': '后端开发岗', 'frontend': '前端开发岗', 'product': '产品岗'}
ROLE_COLOR = {'backend': '#ef4444', 'frontend': '#3b82f6', 'product': '#f59e0b'}


def get_level(total):
    if total >= 90:
        return {'label': '优秀', 'cls': 'excellent'}
    if total >= 75:
        return {'label': '良好', 'cls': 'good'}
    if total >= 60:
        return {'label': '合格', 'cls': 'pass'}
    return {'label': '待改进', 'cls': 'fail'}


def calc_totals(user_id, eval_type):
    user = db.get_user(user_id)
    if not user:
        return {'common': 0, 'role': 0, 'total': 0}
    evs = db.get_evaluations(user_id, eval_type)
    common = sum(evs.get(c['id'], {}).get('score', 0) for c in CRITERIA['common'])
    role = sum(evs.get(c['id'], {}).get('score', 0) for c in CRITERIA[user['role']])
    return {'common': common, 'role': role, 'total': common + role}


# ===== Auth decorators =====
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated


def manager_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        user = db.get_user(session['user_id'])
        if not user or not user['is_manager']:
            flash('仅主管可访问此页面')
            return redirect(url_for('self_eval'))
        return f(*args, **kwargs)
    return decorated


# ===== Routes =====
@app.route('/')
def index():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    user = db.get_user(session['user_id'])
    if user['is_manager']:
        return redirect(url_for('setup'))
    return redirect(url_for('self_eval'))


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        user = db.verify_user(username, password)
        if user:
            session['user_id'] = user['id']
            session['is_manager'] = user['is_manager']
            session['must_change_pwd'] = user['must_change_pwd']
            if user['must_change_pwd']:
                return redirect(url_for('change_pwd'))
            if user['is_manager']:
                return redirect(url_for('setup'))
            return redirect(url_for('self_eval'))
        flash('用户名或密码错误')
    return render_template('login.html')


@app.route('/change_pwd', methods=['GET', 'POST'])
@login_required
def change_pwd():
    if request.method == 'POST':
        new_pwd = request.form.get('new_password', '')
        confirm = request.form.get('confirm_password', '')
        if len(new_pwd) < 4:
            flash('密码至少4位')
        elif new_pwd != confirm:
            flash('两次输入不一致')
        else:
            db.change_password(session['user_id'], new_pwd)
            session['must_change_pwd'] = False
            flash('密码修改成功')
            user = db.get_user(session['user_id'])
            if user['is_manager']:
                return redirect(url_for('setup'))
            return redirect(url_for('self_eval'))
    return render_template('change_pwd.html')


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))


# ===== Setup (Manager only) =====
@app.route('/setup')
@manager_required
def setup():
    users = db.list_users()
    return render_template('setup.html', users=users, role_map=ROLE_MAP, role_color=ROLE_COLOR)


@app.route('/setup/add', methods=['POST'])
@manager_required
def setup_add():
    name = request.form.get('name', '').strip()
    role = request.form.get('role', 'backend')
    username = request.form.get('username', '').strip()
    password = request.form.get('password', '').strip() or '123456'
    if not name or not username:
        flash('姓名和账号不能为空')
        return redirect(url_for('setup'))
    result = db.create_user(username, name, role, password)
    if result is None:
        flash('账号已存在，请更换')
    else:
        flash(f'已添加 {name}，初始密码：{password}')
    return redirect(url_for('setup'))


@app.route('/setup/delete/<int:user_id>', methods=['POST'])
@manager_required
def setup_delete(user_id):
    if user_id == session['user_id']:
        flash('不能删除自己的账号')
    else:
        db.delete_user(user_id)
        flash('已删除')
    return redirect(url_for('setup'))


@app.route('/setup/reset_pwd/<int:user_id>', methods=['POST'])
@manager_required
def setup_reset_pwd(user_id):
    new_pwd = request.form.get('new_password', '123456').strip()
    db.reset_password(user_id, new_pwd)
    flash(f'密码已重置为：{new_pwd}')
    return redirect(url_for('setup'))


# ===== Self Evaluation =====
@app.route('/self_eval')
@login_required
def self_eval():
    user = db.get_user(session['user_id'])
    if user['is_manager']:
        return redirect(url_for('setup'))
    evs = db.get_evaluations(user['id'], 'self')
    criteria = CRITERIA
    role_criteria = CRITERIA[user['role']]
    totals = calc_totals(user['id'], 'self')
    level = get_level(totals['total'])
    return render_template('self_eval.html', user=user, evaluations=evs,
                           criteria=criteria, role_criteria=role_criteria,
                           totals=totals, level=level, role_map=ROLE_MAP,
                           role_color=ROLE_COLOR)


@app.route('/api/save_eval', methods=['POST'])
@login_required
def api_save_eval():
    data = request.json
    eval_type = data.get('eval_type')
    user_id = data.get('user_id')
    items = data.get('items', [])

    # Permission check
    current_user = db.get_user(session['user_id'])
    if eval_type == 'self':
        if user_id != session['user_id']:
            return jsonify({'error': '只能自评自己'}), 403
        evaluator_id = session['user_id']
    elif eval_type == 'manager':
        if not current_user['is_manager']:
            return jsonify({'error': '仅主管可评分'}), 403
        evaluator_id = session['user_id']
    else:
        return jsonify({'error': '无效类型'}), 400

    for item in items:
        db.save_evaluation(user_id, eval_type, evaluator_id,
                          item['dimension_id'], item['score'], item.get('comment', ''))

    totals = calc_totals(user_id, eval_type)
    level = get_level(totals['total'])
    return jsonify({'totals': totals, 'level': level})


# ===== View Result (Employee) =====
@app.route('/view_result')
@login_required
def view_result():
    user = db.get_user(session['user_id'])
    if user['is_manager']:
        return redirect(url_for('setup'))
    self_evs = db.get_evaluations(user['id'], 'self')
    mgr_evs = db.get_evaluations(user['id'], 'manager')
    self_totals = calc_totals(user['id'], 'self')
    mgr_totals = calc_totals(user['id'], 'manager')
    self_level = get_level(self_totals['total'])
    mgr_level = get_level(mgr_totals['total'])
    role_criteria = CRITERIA[user['role']]
    has_mgr_eval = len(mgr_evs) > 0

    return render_template('view_result.html', user=user,
                           self_evaluations=self_evs, manager_evaluations=mgr_evs,
                           criteria=CRITERIA, role_criteria=role_criteria,
                           self_totals=self_totals, mgr_totals=mgr_totals,
                           self_level=self_level, mgr_level=mgr_level,
                           has_mgr_eval=has_mgr_eval,
                           role_map=ROLE_MAP, role_color=ROLE_COLOR)
@app.route('/manager_eval')
@manager_required
def manager_eval():
    target_id = request.args.get('user_id', type=int)
    users = [u for u in db.list_users() if not u['is_manager']]
    target = None
    self_evs = {}
    mgr_evs = {}
    totals = {'common': 0, 'role': 0, 'total': 0}
    self_totals = {'common': 0, 'role': 0, 'total': 0}
    level = {'label': '--', 'cls': ''}
    self_level = {'label': '--', 'cls': ''}

    if target_id:
        target = db.get_user(target_id)
        if target and not target['is_manager']:
            self_evs = db.get_evaluations(target_id, 'self')
            mgr_evs = db.get_evaluations(target_id, 'manager')
            totals = calc_totals(target_id, 'manager')
            level = get_level(totals['total'])
            self_totals = calc_totals(target_id, 'self')
            self_level = get_level(self_totals['total'])

    return render_template('manager_eval.html', users=users, target=target,
                           self_evaluations=self_evs, manager_evaluations=mgr_evs,
                           criteria=CRITERIA, role_criteria=CRITERIA.get(target['role'] if target else 'backend', []),
                           totals=totals, level=level,
                           self_totals=self_totals, self_level=self_level,
                           role_map=ROLE_MAP, role_color=ROLE_COLOR,
                           manager_id=session['user_id'])


# ===== Report =====
@app.route('/report')
@manager_required
def report():
    users = [u for u in db.list_users() if not u['is_manager']]
    report_data = []
    for u in users:
        self_evs = db.get_evaluations(u['id'], 'self')
        mgr_evs = db.get_evaluations(u['id'], 'manager')
        self_totals = calc_totals(u['id'], 'self')
        mgr_totals = calc_totals(u['id'], 'manager')
        report_data.append({
            'user': u,
            'self_evals': self_evs,
            'mgr_evals': mgr_evs,
            'self_totals': self_totals,
            'self_level': get_level(self_totals['total']),
            'mgr_totals': mgr_totals,
            'mgr_level': get_level(mgr_totals['total']),
            'role_criteria': CRITERIA[u['role']],
        })

    # Sort by manager total descending
    report_data.sort(key=lambda x: x['mgr_totals']['total'], reverse=True)

    return render_template('report.html', report_data=report_data,
                           criteria=CRITERIA, role_map=ROLE_MAP, role_color=ROLE_COLOR)


if __name__ == '__main__':
    db.init_db()
    print("=" * 50)
    print("AI应用能力评价系统已启动")
    print("主管登录：账号 admin / 密码 admin123")
    print("=" * 50)
    app.run(host='0.0.0.0', port=5000, debug=True)