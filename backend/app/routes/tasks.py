from flask import Blueprint, request, jsonify
from app.services.task_scheduler import task_scheduler
from app.models.task import TaskModel

bp = Blueprint('tasks', __name__)

@bp.route('', methods=['GET'])
def get_tasks():
    """获取任务列表"""
    status = request.args.get('status')
    try:
        tasks = task_scheduler.get_all_tasks(status)
        
        # 添加运行状态信息
        for task in tasks:
            task['is_running'] = task['id'] in task_scheduler.running_tasks
            # 计算准确率
            if task['completed_num'] > 0:
                task['accuracy'] = round(task['correct_num'] / task['completed_num'] * 100, 1)
            else:
                task['accuracy'] = 0
        
        return jsonify({'tasks': tasks})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@bp.route('/<task_id>', methods=['GET'])
def get_task(task_id):
    """获取单个任务详情"""
    try:
        task = task_scheduler.get_task_status(task_id)
        if task:
            # 计算准确率
            if task['completed_num'] > 0:
                task['accuracy'] = round(task['correct_num'] / task['completed_num'] * 100, 1)
            else:
                task['accuracy'] = 0
            return jsonify({'task': task})
        else:
            return jsonify({'error': '任务不存在'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@bp.route('/<task_id>', methods=['DELETE'])
def delete_task(task_id):
    """删除任务"""
    try:
        # 先停止任务
        task_scheduler.stop_task(task_id)
        # 删除记录
        TaskModel.delete(task_id)
        return jsonify({'status': 'deleted', 'task_id': task_id})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@bp.route('/stats', methods=['GET'])
def get_stats():
    """获取任务统计信息"""
    try:
        return jsonify({
            'running_count': task_scheduler.get_running_count(),
            'queue_size': task_scheduler.get_queue_size(),
            'max_workers': task_scheduler.max_workers
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@bp.route('/batch', methods=['POST'])
def create_batch():
    """创建批量任务"""
    data = request.get_json()
    
    url = data.get('url')
    course_ids = data.get('courseIds', [])
    num_per_course = data.get('numPerCourse', 100)
    accuracy = data.get('accuracy', 100)
    priority = data.get('priority', 5)
    cookie = data.get('cookie')
    
    if not all([url, course_ids, cookie]):
        return jsonify({'error': '缺少必要参数'}), 400
    
    try:
        # 构建课程配置
        course_configs = []
        for course_id in course_ids:
            course_configs.append({
                'course_id': course_id,
                'course_name': f'课程{course_id}',
                'cookie': cookie
            })
        
        batch_id, task_ids = task_scheduler.create_batch_tasks(
            url=url,
            course_configs=course_configs,
            num_per_course=num_per_course,
            accuracy=accuracy,
            priority=priority
        )
        
        return jsonify({
            'batch_id': batch_id,
            'task_ids': task_ids,
            'status': 'created'
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@bp.route('/pause-all', methods=['POST'])
def pause_all():
    """暂停所有任务"""
    try:
        task_scheduler.pause_all()
        return jsonify({'status': 'all_paused'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@bp.route('/resume-all', methods=['POST'])
def resume_all():
    """恢复所有任务"""
    try:
        task_scheduler.resume_all()
        return jsonify({'status': 'all_resumed'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@bp.route('/stop-all', methods=['POST'])
def stop_all():
    """停止所有任务"""
    try:
        task_scheduler.stop_all()
        return jsonify({'status': 'all_stopped'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500
