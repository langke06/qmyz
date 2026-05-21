import sys
import os

# 获取项目根目录
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.append(PROJECT_ROOT)

import threading
import time
import random
import uuid
import csv
from datetime import datetime
from qm_utils.qm import qm_auto, qm_tiku
from app.models.task import TaskModel, LogModel
from app import socketio

class CollectorEngine:
    """题库收集引擎 - 自动答题并收集新题目"""
    
    def __init__(self, task_id, url, course_id, cookie, tiku_path=None):
        self.task_id = task_id
        self.url = url
        self.course_id = course_id
        self.cookie = cookie
        self.tiku_path = tiku_path or os.path.join(PROJECT_ROOT, 'qmyz', f'{course_id}.csv')
        
        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._pause_event = threading.Event()
        
        self.qm = None
        self.tiku_data = {}  # 当前题库数据 {question_text: answer}
        self.collected_count = 0  # 收集到的新题数量
        self.skipped_count = 0  # 题库中已有的题目数量
        self.is_running = False
        
    def initialize(self):
        """初始化收集引擎"""
        try:
            # 加载现有题库
            self._load_tiku()
            
            # 初始化答题引擎（使用空题库，强制从服务器获取题目）
            self.qm = qm_auto(
                url=self.url,
                tiku={},  # 空题库，这样所有题目都会从服务器获取
                courseId=self.course_id,
                JSESSIONID=self.cookie,
                accuracy=100
            )
            
            return True
        except Exception as e:
            self._log('error', f'初始化收集引擎失败: {str(e)}')
            return False
    
    def _load_tiku(self):
        """加载现有题库到内存"""
        self.tiku_data = {}
        if os.path.exists(self.tiku_path):
            try:
                with open(self.tiku_path, 'r', encoding='utf-8') as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        # 使用题目描述作为key
                        question = row.get('subDescript', '').strip()
                        answer = row.get('answer', '').strip()
                        if question:
                            self.tiku_data[question] = answer
                self._log('info', f'已加载现有题库: {len(self.tiku_data)} 题')
            except Exception as e:
                self._log('error', f'加载题库失败: {str(e)}')
    
    def _save_question(self, question_data):
        """保存新题目到题库"""
        try:
            # 检查文件是否存在
            file_exists = os.path.exists(self.tiku_path)
            
            # 准备数据行
            row = {
                'courseId': self.course_id,
                'id': question_data.get('id', ''),
                'subType': question_data.get('subType', ''),
                'optionCount': question_data.get('optionCount', ''),
                'subDescript': question_data.get('subDescript', ''),
                'option0': question_data.get('option0', ''),
                'option1': question_data.get('option1', ''),
                'option2': question_data.get('option2', ''),
                'option3': question_data.get('option3', ''),
                'answer': question_data.get('answer', '')
            }
            
            # 追加到CSV文件
            with open(self.tiku_path, 'a', encoding='utf-8', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=['courseId', 'id', 'subType', 'optionCount', 'subDescript', 'option0', 'option1', 'option2', 'option3', 'answer'])
                if not file_exists:
                    writer.writeheader()
                writer.writerow(row)
            
            # 更新内存中的题库
            question_text = question_data.get('subDescript', '').strip()
            answer = question_data.get('answer', '').strip()
            if question_text:
                self.tiku_data[question_text] = answer
            
            return True
        except Exception as e:
            self._log('error', f'保存题目失败: {str(e)}')
            return False
    
    def collect_single(self):
        """收集单道题目"""
        with self._lock:
            if self._stop_event.is_set():
                return {'status': 'stopped'}
            
            while self._pause_event.is_set():
                time.sleep(0.5)
                if self._stop_event.is_set():
                    return {'status': 'stopped'}
        
        try:
            # 从服务器获取题目（不使用题库匹配）
            result = self.qm.get_next_subject()
            
            if result and 'data' in result:
                question_data = result['data']
                question_text = question_data.get('subDescript', '').strip()
                
                # 检查题目是否已在题库中
                if question_text in self.tiku_data:
                    self.skipped_count += 1
                    self._log('info', f'题目已存在，跳过 | 已收集: {self.collected_count} | 已跳过: {self.skipped_count}')
                    return {'status': 'skipped', 'data': question_data}
                else:
                    # 新题目，保存到题库
                    if self._save_question(question_data):
                        self.collected_count += 1
                        self._log('success', f'✓ 收集到新题 | 已收集: {self.collected_count} | 已跳过: {self.skipped_count}')
                        self._emit_progress()
                        return {'status': 'collected', 'data': question_data}
                    else:
                        return {'status': 'error', 'message': '保存失败'}
            else:
                self._log('warning', '获取题目失败，可能是网络问题')
                return {'status': 'failed'}
                
        except Exception as e:
            self._log('error', f'收集异常: {str(e)}')
            return {'status': 'error', 'message': str(e)}
    
    def auto_collect(self, max_count=0):
        """自动收集循环
        
        Args:
            max_count: 最大收集数量，0表示无限
        """
        self.is_running = True
        TaskModel.update_status(self.task_id, 'running')
        self._log('info', f'开始收集题库，目标: {max_count if max_count > 0 else "无限"}题')
        
        try:
            if max_count <= 0:
                # 无限收集
                while not self._stop_event.is_set():
                    if self._pause_event.is_set():
                        time.sleep(0.5)
                        continue
                    
                    result = self.collect_single()
                    if result['status'] == 'stopped':
                        break
                    
                    # 随机休眠 2-4 秒
                    time.sleep(random.randint(2, 4))
            else:
                # 指定数量收集
                for i in range(max_count):
                    if self._stop_event.is_set():
                        break
                    
                    while self._pause_event.is_set():
                        time.sleep(0.5)
                        if self._stop_event.is_set():
                            break
                    
                    if self._stop_event.is_set():
                        break
                    
                    result = self.collect_single()
                    if result['status'] == 'stopped':
                        break
                    
                    # 随机休眠 2-4 秒
                    time.sleep(random.randint(2, 4))
            
            if not self._stop_event.is_set():
                TaskModel.update_status(self.task_id, 'completed')
                self._log('info', f'收集完成！共收集 {self.collected_count} 道新题')
            
        except Exception as e:
            TaskModel.update_status(self.task_id, 'error', str(e))
            self._log('error', f'收集任务异常: {str(e)}')
        finally:
            self.is_running = False
    
    def pause(self):
        """暂停收集"""
        self._pause_event.set()
        TaskModel.update_status(self.task_id, 'paused')
        self._log('info', '收集已暂停')
    
    def resume(self):
        """恢复收集"""
        self._pause_event.clear()
        TaskModel.update_status(self.task_id, 'running')
        self._log('info', '收集已恢复')
    
    def stop(self):
        """停止收集"""
        self._stop_event.set()
        TaskModel.update_status(self.task_id, 'stopped')
        self._log('info', '收集已停止')
    
    def _log(self, type, message):
        """记录日志"""
        LogModel.create(
            task_id=self.task_id,
            type=type,
            message=message
        )
    
    def _emit_progress(self):
        """推送进度更新"""
        socketio.emit('collect_progress', {
            'task_id': self.task_id,
            'collected': self.collected_count,
            'skipped': self.skipped_count,
            'total': self.collected_count + self.skipped_count
        })
