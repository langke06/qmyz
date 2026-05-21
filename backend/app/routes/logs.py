from flask import Blueprint, request, jsonify
from app.models.task import LogModel

bp = Blueprint('logs', __name__)

@bp.route('/<task_id>', methods=['GET'])
def get_logs(task_id):
    """获取任务日志"""
    limit = request.args.get('limit', type=int)
    try:
        logs = LogModel.get_by_task_id(task_id, limit)
        return jsonify({'logs': logs})
    except Exception as e:
        return jsonify({'error': str(e)}), 500
