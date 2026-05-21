import sys
import os

# 获取项目根目录（backend的上级目录）
# auth.py 路径: backend/app/routes/auth.py
# 需要向上3层到达项目根目录
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.append(PROJECT_ROOT)

from flask import Blueprint, request, jsonify
import requests
import re

bp = Blueprint('auth', __name__)

@bp.route('/get-courses', methods=['POST'])
def get_courses():
    """获取课程列表"""
    data = request.get_json()
    url = data.get('url')
    
    if not url:
        return jsonify({'error': 'URL不能为空'}), 400
    
    try:
        # 获取Cookie
        res = requests.get(url, timeout=10)
        cookie_match = re.match(r'JSESSIONID=\w*', res.headers.get('set-cookie', ''))
        if not cookie_match:
            return jsonify({'error': '无法获取Cookie'}), 400
        
        cookie = cookie_match.group()[len('JSESSIONID='):]
        
        # 验证Cookie
        re_res = requests.get(url, headers={'Cookie': f'JSESSIONID={cookie}'}, timeout=10)
        if re_res.status_code != 200:
            return jsonify({'error': 'Cookie验证失败'}), 400
        
        # 获取课程列表
        cookies = {'JSESSIONID': cookie}
        headers = {
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9',
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        
        response = requests.get(
            'http://112.5.88.114:31101/yiban-web/stu/toCourse.jhtml',
            cookies=cookies,
            headers=headers,
            verify=False,
            timeout=10
        )
        
        # 解析课程列表
        pattern = r'href="toSubject\.jhtml\?courseId=(\d+)".*?<div class="mui-media-body".*?>(.*?)</div>'
        matches = re.findall(pattern, response.text, re.DOTALL)
        
        courses = []
        # 直接使用项目根目录下的 qmyz 文件夹
        qmyz_dir = os.path.join(PROJECT_ROOT, 'qmyz')
        
        # 调试信息
        print(f"[DEBUG] 项目根目录: {PROJECT_ROOT}")
        print(f"[DEBUG] 题库目录: {qmyz_dir}")
        print(f"[DEBUG] 题库目录是否存在: {os.path.exists(qmyz_dir)}")
        
        if os.path.exists(qmyz_dir):
            print(f"[DEBUG] 题库文件列表: {os.listdir(qmyz_dir)}")
        
        for course_id, course_name in matches:
            course_name = course_name.strip()
            # 检查是否有题库
            bank_file = os.path.join(qmyz_dir, f'{course_id}.csv')
            has_bank = os.path.exists(bank_file)
            print(f"[DEBUG] 课程 {course_id}: {bank_file} -> {has_bank}")
            courses.append({
                'id': course_id,
                'name': course_name,
                'hasBank': has_bank
            })
        
        return jsonify({
            'courses': courses,
            'cookie': cookie
        })
        
    except requests.RequestException as e:
        return jsonify({'error': f'网络请求失败: {str(e)}'}), 500
    except Exception as e:
        import traceback
        print(f"[ERROR] {str(e)}")
        print(traceback.format_exc())
        return jsonify({'error': f'服务器错误: {str(e)}'}), 500
