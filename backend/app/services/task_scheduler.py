import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from queue import PriorityQueue
from app.services.answer_engine import ThreadSafeAnswerEngine
from app.models.task import TaskModel
from app import socketio

class TaskScheduler:
    """任务调度器 - 管理多线程答题任务"""
    
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls, max_workers=10):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self, max_workers=10):
        if self._initialized:
            return
        
        self.max_workers = max_workers
        self.executor = ThreadPoolExecutor(max_workers=max_workers)
        self.task_queue = PriorityQueue()
        self.running_tasks = {}  # task_id -> (engine, future)
        self.engines = {}  # task_id -> ThreadSafeAnswerEngine
        self._lock = threading.Lock()
        self._initialized = True
        
        # 启动任务分发线程
        self.dispatcher_thread = threading.Thread(target=self._dispatch_tasks, daemon=True)
        self.dispatcher_thread.start()
    
    def submit_task(self, url, course_id, course_name, cookie, num=0, accuracy=100, mode='auto', priority=5):
        """提交新任务"""
        task_id = str(uuid.uuid4())
        
        # 创建数据库记录
        TaskModel.create(
            task_id=task_id,
            course_id=course_id,
            course_name=course_name,
            target_num=num,
            target_accuracy=accuracy,
            mode=mode,
            priority=priority
        )
        
        # 创建答题引擎
        engine = ThreadSafeAnswerEngine(
            task_id=task_id,
            url=url,
            course_id=course_id,
            cookie=cookie,
            accuracy=accuracy
        )
        
        if not engine.initialize():
            TaskModel.update_status(task_id, 'error', '初始化答题引擎失败')
            return None
        
        with self._lock:
            self.engines[task_id] = engine
        
        # 添加到优先级队列
        # 优先级数字越小优先级越高
        self.task_queue.put((priority, task_id, {
            'engine': engine,
            'num': num,
            'mode': mode
        }))
        
        # 通知前端
        socketio.emit('task_created', {
            'task_id': task_id,
            'course_id': course_id,
            'course_name': course_name,
            'status': 'pending'
        })
        
        return task_id
    
    def _dispatch_tasks(self):
        """任务分发线程"""
        while True:
            try:
                priority, task_id, task_data = self.task_queue.get()
                engine = task_data['engine']
                num = task_data['num']
                
                # 提交到线程池执行
                future = self.executor.submit(engine.auto_answer, num)
                
                with self._lock:
                    self.running_tasks[task_id] = (engine, future)
                
                # 等待任务完成
                future.add_done_callback(
                    lambda f, tid=task_id: self._task_completed(tid, f)
                )
                
            except Exception as e:
                print(f"任务分发异常: {e}")
    
    def _task_completed(self, task_id, future):
        """任务完成回调"""
        with self._lock:
            if task_id in self.running_tasks:
                del self.running_tasks[task_id]
        
        try:
            future.result()
        except Exception as e:
            TaskModel.update_status(task_id, 'error', str(e))
            socketio.emit('task_error', {
                'task_id': task_id,
                'error': str(e)
            })
    
    def pause_task(self, task_id):
        """暂停任务"""
        with self._lock:
            if task_id in self.engines:
                self.engines[task_id].pause()
                return True
        return False
    
    def resume_task(self, task_id):
        """恢复任务"""
        with self._lock:
            if task_id in self.engines:
                self.engines[task_id].resume()
                return True
        return False
    
    def stop_task(self, task_id):
        """停止任务"""
        with self._lock:
            if task_id in self.engines:
                self.engines[task_id].stop()
                # 等待任务结束
                if task_id in self.running_tasks:
                    _, future = self.running_tasks[task_id]
                    future.cancel()
                return True
        return False
    
    def get_task_status(self, task_id):
        """获取任务状态"""
        task = TaskModel.get_by_id(task_id)
        if not task:
            return None
        
        with self._lock:
            if task_id in self.engines:
                engine = self.engines[task_id]
                task['is_running'] = engine.is_running
        
        return task
    
    def get_all_tasks(self, status=None):
        """获取所有任务"""
        return TaskModel.get_all(status)
    
    def get_running_count(self):
        """获取正在运行的任务数"""
        with self._lock:
            return len(self.running_tasks)
    
    def get_queue_size(self):
        """获取队列中的任务数"""
        return self.task_queue.qsize()
    
    def create_batch_tasks(self, url, course_configs, num_per_course=100, accuracy=100, max_concurrency=3, priority=5):
        """创建批量任务
        
        Args:
            course_configs: [{'course_id': '7', 'course_name': '课程7', 'cookie': 'xxx'}, ...]
        """
        batch_id = str(uuid.uuid4())
        task_ids = []
        
        for config in course_configs:
            task_id = self.submit_task(
                url=url,
                course_id=config['course_id'],
                course_name=config['course_name'],
                cookie=config['cookie'],
                num=num_per_course,
                accuracy=accuracy,
                priority=priority
            )
            if task_id:
                task_ids.append(task_id)
        
        return batch_id, task_ids
    
    def pause_all(self):
        """暂停所有运行中的任务"""
        with self._lock:
            for task_id, (engine, _) in self.running_tasks.items():
                engine.pause()
    
    def resume_all(self):
        """恢复所有暂停的任务"""
        with self._lock:
            for task_id, (engine, _) in self.running_tasks.items():
                engine.resume()
    
    def stop_all(self):
        """停止所有任务"""
        with self._lock:
            for task_id, (engine, future) in list(self.running_tasks.items()):
                engine.stop()
                future.cancel()

# 全局任务调度器实例
task_scheduler = TaskScheduler(max_workers=10)
