import sys
import os

# 获取项目根目录
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.append(PROJECT_ROOT)

import threading
import time
import random
import uuid
from datetime import datetime
from qm_utils.qm import qm_auto, qm_tiku
from app.models.task import TaskModel, LogModel
from app import socketio

class ThreadSafeAnswerEngine:
    """线程安全的答题引擎包装"""
    
    def __init__(self, task_id, url, course_id, cookie, accuracy=100, tiku_path=None):
        self.task_id = task_id
        self.url = url
        self.course_id = course_id
        self.cookie = cookie
        self.accuracy = accuracy
        # 使用绝对路径
        if tiku_path:
            self.tiku_path = tiku_path
        else:
            self.tiku_path = os.path.join(PROJECT_ROOT, 'qmyz', f'{course_id}.csv')
        
        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._pause_event = threading.Event()
        
        self.qm = None
        self.current_question = None
        self.is_running = False
        
    def initialize(self):
        """初始化答题引擎"""
        try:
            # 加载题库
            if not os.path.exists(self.tiku_path):
                raise FileNotFoundError(f"题库文件不存在: {self.tiku_path}")
            
            ti = qm_tiku(self.tiku_path)
            
            # 初始化答题引擎
            self.qm = qm_auto(
                url=self.url,
                tiku=ti.tiku,
                courseId=self.course_id,
                JSESSIONID=self.cookie,
                accuracy=self.accuracy
            )
            
            return True
        except Exception as e:
            self._log('error', f'初始化答题引擎失败: {str(e)}')
            return False
    
    def do_single_answer(self):
        """执行单次答题"""
        with self._lock:
            if self._stop_event.is_set():
                return {'status': 'stopped'}
            
            while self._pause_event.is_set():
                time.sleep(0.5)
                if self._stop_event.is_set():
                    return {'status': 'stopped'}
        
        try:
            # 获取题目
            result = self.qm.do()
            
            if result:
                # 更新进度到数据库
                TaskModel.update_progress(
                    self.task_id,
                    self.qm.num[0] + self.qm.num[1],  # 已完成总数
                    self.qm.num[0],  # 正确数
                    self.qm.num[1]   # 错误数
                )
                
                # 记录日志
                accuracy = self.qm.calculate_accuracy()
                if self.qm.num[0] > 0 or self.qm.num[1] > 0:
                    is_correct = self.qm.num[0] > 0  # 简化判断，实际需要根据返回结果
                    self._log(
                        'success' if is_correct else 'error',
                        f"答题{'正确' if is_correct else '错误'} - 当前答对{self.qm.num[0]}道，准确率{accuracy:.1f}%"
                    )
                
                # 推送实时更新
                self._emit_progress()
                
                return {'status': 'success', 'result': result}
            else:
                self._log('warning', '答题失败，可能是网络问题或题目类型不支持')
                return {'status': 'failed'}
                
        except Exception as e:
            self._log('error', f'答题异常: {str(e)}')
            return {'status': 'error', 'message': str(e)}
    
    def auto_answer(self, num=0):
        """自动答题循环"""
        self.is_running = True
        TaskModel.update_status(self.task_id, 'running')
        self._log('info', f'开始自动答题，目标: {num if num > 0 else "无限"}题')
        
        try:
            if num <= 0:
                # 无限答题
                while not self._stop_event.is_set():
                    if self._pause_event.is_set():
                        time.sleep(0.5)
                        continue
                    
                    result = self.do_single_answer()
                    if result['status'] == 'stopped':
                        break
                    
                    # 随机休眠 3-6 秒
                    time.sleep(random.randint(3, 6))
            else:
                # 指定数量答题
                for i in range(num):
                    if self._stop_event.is_set():
                        break
                    
                    while self._pause_event.is_set():
                        time.sleep(0.5)
                        if self._stop_event.is_set():
                            break
                    
                    if self._stop_event.is_set():
                        break
                    
                    result = self.do_single_answer()
                    if result['status'] in ['stopped', 'error']:
                        break
                    
                    # 随机休眠 3-6 秒
                    time.sleep(random.randint(3, 6))
            
            if not self._stop_event.is_set():
                TaskModel.update_status(self.task_id, 'completed')
                self._log('info', '答题任务已完成')
            
        except Exception as e:
            TaskModel.update_status(self.task_id, 'error', str(e))
            self._log('error', f'答题任务异常: {str(e)}')
        finally:
            self.is_running = False
    
    def pause(self):
        """暂停答题"""
        self._pause_event.set()
        TaskModel.update_status(self.task_id, 'paused')
        self._log('info', '答题已暂停')
    
    def resume(self):
        """恢复答题"""
        self._pause_event.clear()
        TaskModel.update_status(self.task_id, 'running')
        self._log('info', '答题已恢复')
    
    def stop(self):
        """停止答题"""
        self._stop_event.set()
        TaskModel.update_status(self.task_id, 'stopped')
        self._log('info', '答题已停止')
    
    def _log(self, type, message, **kwargs):
        """记录日志"""
        LogModel.create(
            task_id=self.task_id,
            type=type,
            message=message,
            **kwargs
        )
    
    def _emit_progress(self):
        """推送进度更新"""
        if self.qm:
            total = self.qm.num[0] + self.qm.num[1]
            accuracy = self.qm.calculate_accuracy()
            
            socketio.emit('answer_progress', {
                'task_id': self.task_id,
                'completed': total,
                'correct': self.qm.num[0],
                'wrong': self.qm.num[1],
                'accuracy': accuracy
            })
