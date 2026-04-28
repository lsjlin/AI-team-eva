// Toggle criteria section
function toggleCriteria(el) {
  const body = el.nextElementSibling;
  body.classList.toggle('open');
  el.textContent = body.classList.contains('open') ? '评分标准 ▲' : '评分标准 ▼';
}

// Slider change handler
function onSliderChange(slider) {
  const dim = slider.dataset.dim;
  const val = parseInt(slider.value);
  document.getElementById('sv-' + slider.dataset.type + '-' + dim).textContent = val;

  // Update diff display if manager
  if (slider.dataset.type === 'manager') {
    const diffEl = document.getElementById('diff-mgr-' + dim);
    if (diffEl) diffEl.textContent = val + '分';
  }

  // Auto-calculate summary
  updateSummary(slider.dataset.type, parseInt(slider.dataset.user));
}

// Calculate and update summary
function updateSummary(evalType, userId) {
  const prefix = evalType === 'self' ? 'sum' : 'mgr';
  const sliders = document.querySelectorAll(`.score-slider[data-type="${evalType}"][data-user="${userId}"]`);

  let commonTotal = 0;
  let roleTotal = 0;
  let total = 0;
  const commonIds = ['c1', 'c2', 'c3', 'c4'];

  sliders.forEach(s => {
    const dim = s.dataset.dim;
    const val = parseInt(s.value);
    total += val;
    if (commonIds.includes(dim)) {
      commonTotal += val;
    } else {
      roleTotal += val;
    }
  });

  const level = getLevel(total);

  const commonEl = document.getElementById(prefix + '-common');
  const roleEl = document.getElementById(prefix + '-role');
  const totalEl = document.getElementById(prefix + '-total');
  const levelEl = document.getElementById(prefix + '-level');

  if (commonEl) commonEl.textContent = commonTotal;
  if (roleEl) roleEl.textContent = roleTotal;
  if (totalEl) {
    totalEl.textContent = total;
    totalEl.className = 's-value ' + level.cls;
  }
  if (levelEl) levelEl.innerHTML = `<span class="level-badge ${level.cls}">${level.label}</span>`;
}

function getLevel(total) {
  if (total >= 90) return { label: '优秀', cls: 'excellent' };
  if (total >= 75) return { label: '良好', cls: 'good' };
  if (total >= 60) return { label: '合格', cls: 'pass' };
  return { label: '待改进', cls: 'fail' };
}

// Save evaluation via API
function saveEvaluation(evalType, userId) {
  const sliders = document.querySelectorAll(`.score-slider[data-type="${evalType}"][data-user="${userId}"]`);
  const textareas = document.querySelectorAll(`.self-eval[data-type="${evalType}-comment"]`);

  const items = [];
  sliders.forEach(s => {
    const dim = s.dataset.dim;
    const commentEl = document.querySelector(`.self-eval[data-dim="${dim}"][data-type="${evalType}-comment"]`);
    items.push({
      dimension_id: dim,
      score: parseInt(s.value),
      comment: commentEl ? commentEl.value : ''
    });
  });

  fetch('/api/save_eval', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      eval_type: evalType,
      user_id: userId,
      items: items
    })
  })
  .then(r => r.json())
  .then(data => {
    if (data.error) {
      alert('保存失败：' + data.error);
    } else {
      alert('保存成功！' + (data.level ? ` 总分：${data.totals.total}分，等级：${data.level.label}` : ''));
    }
  })
  .catch(err => {
    alert('网络错误，请重试');
  });
}