from flask import Blueprint, request, jsonify
from app.services.fight_collector import FightCollector
import threading
import uuid

bp = Blueprint('collector', __name__)

# 存储收集任务引擎
collector_engines = {}
collector_lock = threading.Lock()

@bp.route('/start', methods=['POST'])
def start_collection():
    """开始AI对战收集题库"""
    data = request.get_json()
    
    course_id = data.get('courseId')
    cookie = data.get('cookie')
    max_rounds = data.get('maxRounds', 0)  # 0表示无限对战
    
    if not all([course_id, cookie]):
        return jsonify({'error': '缺少必要参数'}), 400
    
    try:
        task_id = str(uuid.uuid4())
        
        # 创建AI对战收集器
        engine = FightCollector(
            task_id=task_id,
            course_id=course_id,
            cookie=cookie
        )
        
        if not engine.initialize():
            return jsonify({'error': '初始化收集引擎失败'}), 500
        
        # 保存引擎实例
        with collector_lock:
            collector_engines[task_id] = engine
        
        # 启动收集线程
        thread = threading.Thread(target=engine.auto_collect, args=(max_rounds,))
        thread.daemon = True
        thread.start()
        
        return jsonify({
            'task_id': task_id,
            'status': 'started',
            'message': 'AI对战收集任务已启动'
        })
        
    except Exception as e:
        import traceback
        print(f"[ERROR] 启动收集失败: {str(e)}")
        print(traceback.format_exc())
        return jsonify({'error': f'启动收集失败: {str(e)}'}), 500

@bp.route('/pause/<task_id>', methods=['POST'])
def pause_collection(task_id):
    """暂停收集"""
    try:
        with collector_lock:
            if task_id in collector_engines:
                collector_engines[task_id].pause()
                return jsonify({'status': 'paused', 'task_id': task_id})
            else:
                return jsonify({'error': '任务不存在'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@bp.route('/resume/<task_id>', methods=['POST'])
def resume_collection(task_id):
    """恢复收集"""
    try:
        with collector_lock:
            if task_id in collector_engines:
                collector_engines[task_id].resume()
                return jsonify({'status': 'resumed', 'task_id': task_id})
            else:
                return jsonify({'error': '任务不存在'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@bp.route('/stop/<task_id>', methods=['POST'])
def stop_collection(task_id):
    """停止收集"""
    try:
        with collector_lock:
            if task_id in collector_engines:
                collector_engines[task_id].stop()
                return jsonify({'status': 'stopped', 'task_id': task_id})
            else:
                return jsonify({'error': '任务不存在'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@bp.route('/status/<task_id>', methods=['GET'])
def get_status(task_id):
    """获取收集状态"""
    try:
        with collector_lock:
            if task_id in collector_engines:
                engine = collector_engines[task_id]
                return jsonify({
                    'task_id': task_id,
                    'is_running': engine.is_running,
                    'collected': engine.collected_count,
                    'skipped': engine.skipped_count,
                    'fights': engine.fight_count,
                    'total': engine.collected_count + engine.skipped_count
                })
            else:
                return jsonify({'error': '任务不存在'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500
