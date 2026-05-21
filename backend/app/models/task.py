import sqlite3
import os
from datetime import datetime
from config import Config

def get_db():
    conn = sqlite3.connect(Config.SQLALCHEMY_DATABASE_URI.replace('sqlite:///', ''))
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    db_path = Config.SQLALCHEMY_DATABASE_URI.replace('sqlite:///', '')
    os.makedirs(os.path.dirname(db_path) or '.', exist_ok=True)
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # 创建任务表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS tasks (
            id TEXT PRIMARY KEY,
            course_id TEXT NOT NULL,
            course_name TEXT,
            status TEXT CHECK(status IN ('pending', 'running', 'paused', 'completed', 'stopped', 'error')),
            target_num INTEGER,
            completed_num INTEGER DEFAULT 0,
            correct_num INTEGER DEFAULT 0,
            wrong_num INTEGER DEFAULT 0,
            target_accuracy INTEGER,
            mode TEXT,
            priority INTEGER DEFAULT 5,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            started_at TIMESTAMP,
            completed_at TIMESTAMP,
            error_message TEXT
        )
    ''')
    
    # 创建日志表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS task_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            task_id TEXT NOT NULL,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            type TEXT CHECK(type IN ('info', 'success', 'error', 'warning')),
            message TEXT,
            question_id TEXT,
            question_text TEXT,
            answer TEXT,
            is_correct BOOLEAN,
            FOREIGN KEY (task_id) REFERENCES tasks(id)
        )
    ''')
    
    # 创建批量任务表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS batch_tasks (
            id TEXT PRIMARY KEY,
            task_ids TEXT,
            status TEXT,
            total_tasks INTEGER,
            completed_tasks INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            completed_at TIMESTAMP
        )
    ''')
    
    # 创建索引
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_task_logs_task_id ON task_logs(task_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_task_logs_timestamp ON task_logs(timestamp)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_tasks_status ON tasks(status)')
    
    conn.commit()
    conn.close()

class TaskModel:
    @staticmethod
    def create(task_id, course_id, course_name, target_num, target_accuracy, mode='auto', priority=5):
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO tasks (id, course_id, course_name, status, target_num, target_accuracy, mode, priority)
            VALUES (?, ?, ?, 'pending', ?, ?, ?, ?)
        ''', (task_id, course_id, course_name, target_num, target_accuracy, mode, priority))
        conn.commit()
        conn.close()
    
    @staticmethod
    def update_status(task_id, status, error_message=None):
        conn = get_db()
        cursor = conn.cursor()
        
        if status == 'running':
            cursor.execute('''
                UPDATE tasks SET status = ?, started_at = ? WHERE id = ?
            ''', (status, datetime.now(), task_id))
        elif status in ['completed', 'stopped', 'error']:
            cursor.execute('''
                UPDATE tasks SET status = ?, completed_at = ? WHERE id = ?
            ''', (status, datetime.now(), task_id))
        else:
            cursor.execute('''
                UPDATE tasks SET status = ? WHERE id = ?
            ''', (status, task_id))
        
        if error_message:
            cursor.execute('UPDATE tasks SET error_message = ? WHERE id = ?', (error_message, task_id))
        
        conn.commit()
        conn.close()
    
    @staticmethod
    def update_progress(task_id, completed_num, correct_num, wrong_num):
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('''
            UPDATE tasks SET completed_num = ?, correct_num = ?, wrong_num = ? WHERE id = ?
        ''', (completed_num, correct_num, wrong_num, task_id))
        conn.commit()
        conn.close()
    
    @staticmethod
    def get_by_id(task_id):
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM tasks WHERE id = ?', (task_id,))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None
    
    @staticmethod
    def get_all(status=None):
        conn = get_db()
        cursor = conn.cursor()
        
        if status:
            cursor.execute('SELECT * FROM tasks WHERE status = ? ORDER BY created_at DESC', (status,))
        else:
            cursor.execute('SELECT * FROM tasks ORDER BY created_at DESC')
        
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]
    
    @staticmethod
    def delete(task_id):
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('DELETE FROM task_logs WHERE task_id = ?', (task_id,))
        cursor.execute('DELETE FROM tasks WHERE id = ?', (task_id,))
        conn.commit()
        conn.close()

class LogModel:
    @staticmethod
    def create(task_id, type, message, question_id=None, question_text=None, answer=None, is_correct=None):
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO task_logs (task_id, type, message, question_id, question_text, answer, is_correct)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (task_id, type, message, question_id, question_text, answer, is_correct))
        conn.commit()
        conn.close()
    
    @staticmethod
    def get_by_task_id(task_id, limit=None):
        conn = get_db()
        cursor = conn.cursor()
        
        if limit:
            cursor.execute('''
                SELECT * FROM task_logs WHERE task_id = ? ORDER BY timestamp DESC LIMIT ?
            ''', (task_id, limit))
        else:
            cursor.execute('''
                SELECT * FROM task_logs WHERE task_id = ? ORDER BY timestamp DESC
            ''', (task_id,))
        
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]
