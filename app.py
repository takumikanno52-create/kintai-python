from flask import Flask, request, jsonify, send_from_directory
import sqlite3, os
from datetime import datetime

app = Flask(__name__, static_folder='public', static_url_path='')

DB_PATH = os.path.join(os.path.dirname(__file__), 'attendance.db')

def get_db():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    con = get_db()
    con.execute('''
        CREATE TABLE IF NOT EXISTS time_logs (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            date       TEXT NOT NULL,
            type       TEXT NOT NULL,
            stamped_at TEXT NOT NULL
        )
    ''')
    con.commit()
    con.close()

# ── トップページ ──
@app.route('/')
def index():
    return send_from_directory('public', 'index.html')

# ── 打刻ログ取得 ──
@app.route('/api/logs/<date>')
def get_logs(date):
    con = get_db()
    rows = con.execute(
        'SELECT type, stamped_at FROM time_logs WHERE date = ? ORDER BY stamped_at ASC',
        (date,)
    ).fetchall()
    con.close()
    return jsonify([dict(r) for r in rows])

# ── 打刻処理 ──
@app.route('/api/stamp', methods=['POST'])
def stamp():
    data   = request.get_json() or request.form
    action = data.get('action')
    now    = datetime.now()
    today  = now.strftime('%Y-%m-%d')
    now_str= now.strftime('%Y-%m-%d %H:%M:%S')

    con  = get_db()
    last = con.execute(
        'SELECT type FROM time_logs WHERE date = ? ORDER BY stamped_at DESC LIMIT 1',
        (today,)
    ).fetchone()
    last_type = last['type'] if last else None

    valid_map = {
        None:          ['start'],
        'start':       ['break_start', 'end'],
        'break_start': ['break_end'],
        'break_end':   ['break_start', 'end'],
        'end':         [],
    }

    if action not in valid_map.get(last_type, []):
        con.close()
        return jsonify({'ok': False, 'msg': '現在その操作はできません'})

    con.execute(
        'INSERT INTO time_logs (date, type, stamped_at) VALUES (?, ?, ?)',
        (today, action, now_str)
    )
    con.commit()
    con.close()

    msgs = {
        'start':       '勤務を開始しました',
        'break_start': '休憩を開始しました',
        'break_end':   '休憩を終了しました',
        'end':         '勤務を終了しました',
    }
    return jsonify({'ok': True, 'msg': msgs[action], 'last_type': action})

# ── 集計API ──
@app.route('/api/summary')
def summary():
    from_date = request.args.get('from')
    to_date   = request.args.get('to')

    con  = get_db()
    rows = con.execute(
        'SELECT date, type, stamped_at FROM time_logs WHERE date BETWEEN ? AND ? ORDER BY date, stamped_at',
        (from_date, to_date)
    ).fetchall()
    con.close()

    by_date = {}
    for row in rows:
        by_date.setdefault(row['date'], []).append(dict(row))

    result = {}
    for date, logs in by_date.items():
        work_sec = 0
        work_start = None
        for log in logs:
            t = datetime.strptime(log['stamped_at'], '%Y-%m-%d %H:%M:%S').timestamp()
            if log['type'] == 'start':
                work_start = t
            elif log['type'] == 'break_start':
                if work_start:
                    work_sec += t - work_start
                    work_start = None
            elif log['type'] == 'break_end':
                work_start = t
            elif log['type'] == 'end':
                if work_start:
                    work_sec += t - work_start
                    work_start = None
        if work_start:
            work_sec += datetime.now().timestamp() - work_start
        result[date] = round(work_sec / 3600, 2)

    return jsonify({'data': result, 'base': 8.0})

# ── 本日の打刻ログ削除 ──
@app.route('/api/reset', methods=['POST'])
def reset():
    today = datetime.now().strftime('%Y-%m-%d')
    con   = get_db()
    con.execute('DELETE FROM time_logs WHERE date = ?', (today,))
    con.commit()
    con.close()
    return jsonify({'ok': True, 'msg': '本日の打刻ログを削除しました'})
# ── 打刻1件削除 ──
@app.route('/api/delete_log', methods=['POST'])
def delete_log():
    data       = request.get_json()
    stamped_at = data.get('stamped_at')
    con        = get_db()
    con.execute('DELETE FROM time_logs WHERE stamped_at = ?', (stamped_at,))
    con.commit()
    con.close()
    return jsonify({'ok': True, 'msg': '削除しました'})
if __name__ == '__main__':
    init_db()
    app.run(debug=True, port=3000)