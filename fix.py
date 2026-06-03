with open('public/index.html', 'r', encoding='utf-8') as f:
    html = f.read()

# すでに追加済みかチェックしてから追加
if 'deleteLog' not in html:
    html = html.replace(
        '<div class="log-section">',
        '<div style="text-align:right;margin-bottom:12px"><button onclick="resetToday()" style="width:140px;border:1.5px solid #888580;border-radius:6px;background:#fff;color:#888580;font-size:12px;padding:10px 0;cursor:pointer">本日をリセット</button></div>\n  <div class="log-section">',
        1
    )
    html = html.replace(
        "function renderLogs(logs) {\n  const typeLabel = {start:'▶ 勤務開始',break_start:'⏸ 休憩開始',break_end:'▶ 休憩終了',end:'■ 勤務終了'};",
        """function renderLogs(logs) {
  const typeLabel = {start:'▶ 勤務開始',break_start:'⏸ 休憩開始',break_end:'▶ 休憩終了',end:'■ 勤務終了'};"""
    )
    html = html.replace(
        "      <span class=\"log-time\">${l.stamped_at.slice(11,19)}</span>\n    </div>`).join('');",
        """      <span style="display:flex;align-items:center;gap:12px">
        <span class="log-time">${l.stamped_at.slice(11,19)}</span>
        <button onclick="deleteLog('${l.stamped_at}')" style="border:1px solid #8b1a1a;border-radius:4px;background:#fff;color:#8b1a1a;font-size:11px;padding:3px 8px;cursor:pointer">削除</button>
      </span>
    </div>`).join('');"""
    )
    html = html.replace(
        'initStamp();',
        """async function resetToday() {
  if (!confirm('本日の打刻ログをすべて削除しますか？')) return;
  const res = await fetch('/api/reset', { method: 'POST' });
  const data = await res.json();
  showToast(data.msg);
  if (data.ok) setTimeout(() => initStamp(), 600);
}
async function deleteLog(stamped_at) {
  if (!confirm('この打刻を削除しますか？')) return;
  const res = await fetch('/api/delete_log', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ stamped_at })
  });
  const data = await res.json();
  showToast(data.msg);
  if (data.ok) setTimeout(() => initStamp(), 600);
}
initStamp();"""
    )
    print('追加完了！')
else:
    print('すでに追加済みです')

with open('public/index.html', 'w', encoding='utf-8') as f:
    f.write(html)