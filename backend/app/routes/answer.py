from flask import Blueprint, request, jsonify
from app.services.task_scheduler import task_scheduler

bp = Blueprint('answer', __name__)

@bp.route('/start', methods=['POST'])
def start_answer():
    """开始答题"""
    data = request.get_json()
    
    url = data.get('url')
    course_id = data.get('courseId')
    course_name = data.get('courseName', f'课程{course_id}')
    cookie = data.get('cookie')
    num = data.get('num', 0)
    accuracy = data.get('accuracy', 100)
    mode = data.get('mode', 'auto')
    priority = data.get('priority', 5)
    
    if not all([url, course_id, cookie]):
        return jsonify({'error': '缺少必要参数'}), 400
    
    try:
        task_id = task_scheduler.submit_task(
            url=url,
            course_id=course_id,
            course_name=course_name,
            cookie=cookie,
            num=num,
            accuracy=accuracy,
            mode=mode,
            priority=priority
        )
        
        if task_id:
            return jsonify({
                'task_id': task_id,
                'status': 'started',
                'message': '答题任务已启动'
            })
        else:
            # 获取最后创建的任务的错误信息
            import os
            from app.models.task import TaskModel
            # 由于task_id为None，说明初始化失败，检查题库是否存在
            tiku_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))), 'qmyz', f'{course_id}.csv')
            if not os.path.exists(tiku_path):
                return jsonify({'error': f'题库文件不存在: {course_id}.csv'}), 500
            return jsonify({'error': '初始化答题引擎失败，请检查题库文件格式'}), 500
            
    except Exception as e:
        import traceback
        print(f"[ERROR] 创建任务失败: {str(e)}")
        print(traceback.format_exc())
        return jsonify({'error': f'创建任务失败: {str(e)}'}), 500

@bp.route('/pause/<task_id>', methods=['POST'])
def pause_answer(task_id):
    """暂停答题"""
    try:
        if task_scheduler.pause_task(task_id):
            return jsonify({'status': 'paused', 'task_id': task_id})
        else:
            return jsonify({'error': '任务不存在'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@bp.route('/resume/<task_id>', methods=['POST'])
def resume_answer(task_id):
    """恢复答题"""
    try:
        if task_scheduler.resume_task(task_id):
            return jsonify({'status': 'resumed', 'task_id': task_id})
        else:
            return jsonify({'error': '任务不存在'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@bp.route('/stop/<task_id>', methods=['POST'])
def stop_answer(task_id):
    """停止答题"""
    try:
        if task_scheduler.stop_task(task_id):
            return jsonify({'status': 'stopped', 'task_id': task_id})
        else:
            return jsonify({'error': '任务不存在'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500
