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
import json
import re
import requests
import base64
from datetime import datetime
from app.models.task import TaskModel, LogModel
from app import socketio

# 导入AES解密
from Crypto.Cipher import AES
from Crypto.Util.Padding import unpad

def fix_base64_padding(b64_string):
    return b64_string + "=" * (-len(b64_string) % 4)

def aes_ecb_decrypt(ciphertext_base64, key_base64):
    """AES ECB 解密函数"""
    try:
        ciphertext_base64 = fix_base64_padding(ciphertext_base64)
        key_base64 = fix_base64_padding(key_base64)
        ciphertext = base64.b64decode(ciphertext_base64)
        key = base64.b64decode(key_base64)
        cipher = AES.new(key, AES.MODE_ECB)
        decrypted_data = unpad(cipher.decrypt(ciphertext), AES.block_size)
        return decrypted_data.decode("utf-8")
    except Exception as e:
        # 解密失败返回原文
        return ciphertext_base64

class FightCollector:
    """AI对战收集器 - 通过人机对战收集新题目"""
    
    def __init__(self, task_id, course_id, cookie, tiku_path=None):
        self.task_id = task_id
        self.course_id = course_id
        self.cookie = cookie
        self.tiku_path = tiku_path or os.path.join(PROJECT_ROOT, 'qmyz', f'{course_id}.csv')
        
        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._pause_event = threading.Event()
        
        self.tiku_data = {}  # 当前题库数据 {subject_id: answer}
        self.collected_count = 0  # 收集到的新题数量
        self.skipped_count = 0  # 题库中已有的题目数量
        self.fight_count = 0  # 对战次数
        self.is_running = False
        
        # API配置
        self.base_url = "http://112.5.88.114:31101"
        self.cookies = {'JSESSIONID': cookie}
        self.headers = {
            'Accept': 'application/json',
            'Accept-Language': 'zh-CN,zh;q=0.9',
            'Content-Type': 'application/x-www-form-urlencoded',
            'Origin': self.base_url,
            'Referer': f'{self.base_url}/yiban-web/stu/toCombatLoading.jhtml?fightType=1&courseId={course_id}',
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'X-Requested-With': 'XMLHttpRequest',
        }
        
    def initialize(self):
        """初始化收集器"""
        try:
            # 加载现有题库
            self._load_tiku()
            self._log('info', f'AI对战收集器初始化完成，当前题库: {len(self.tiku_data)} 题')
            return True
        except Exception as e:
            self._log('error', f'初始化收集器失败: {str(e)}')
            return False
    
    def _load_tiku(self):
        """加载现有题库到内存"""
        self.tiku_data = {}
        if os.path.exists(self.tiku_path):
            try:
                with open(self.tiku_path, 'r', encoding='utf-8') as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        # 使用题目ID作为key
                        subject_id = row.get('id', '').strip()
                        answer = row.get('answer', '').strip()
                        if subject_id:
                            self.tiku_data[subject_id] = answer
            except Exception as e:
                self._log('error', f'加载题库失败: {str(e)}')
    
    def _save_question(self, question_data):
        """保存新题目到题库"""
        try:
            # AES密钥
            key_base64 = "ZDBmMTNiZGI3MDRhMWVhMWE3MTcwNjJiNTk0NzY0ODg"
            
            # 解密题目内容
            sub_descript = question_data.get('subDescript', '')
            option0 = question_data.get('option0', '')
            option1 = question_data.get('option1', '')
            option2 = question_data.get('option2', '')
            option3 = question_data.get('option3', '')
            
            # 尝试解密
            try:
                sub_descript = aes_ecb_decrypt(sub_descript, key_base64)
                option0 = aes_ecb_decrypt(option0, key_base64)
                option1 = aes_ecb_decrypt(option1, key_base64)
                option2 = aes_ecb_decrypt(option2, key_base64)
                option3 = aes_ecb_decrypt(option3, key_base64)
            except:
                # 解密失败使用原文
                pass
            
            # 检查文件是否存在
            file_exists = os.path.exists(self.tiku_path)
            
            # 准备数据行
            row = {
                'courseId': self.course_id,
                'id': question_data.get('id', ''),
                'subType': question_data.get('subType', ''),
                'optionCount': question_data.get('optionCount', ''),
                'subDescript': sub_descript,
                'option0': option0,
                'option1': option1,
                'option2': option2,
                'option3': option3,
                'answer': question_data.get('answer', '')
            }
            
            # 追加到CSV文件
            with open(self.tiku_path, 'a', encoding='utf-8', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=['courseId', 'id', 'subType', 'optionCount', 'subDescript', 'option0', 'option1', 'option2', 'option3', 'answer'])
                if not file_exists:
                    writer.writeheader()
                writer.writerow(row)
            
            # 更新内存中的题库
            subject_id = question_data.get('id', '').strip()
            answer = question_data.get('answer', '').strip()
            if subject_id:
                self.tiku_data[subject_id] = answer
            
            return True
        except Exception as e:
            self._log('error', f'保存题目失败: {str(e)}')
            return False
    
    def _start_fight(self):
        """开始人机对战"""
        try:
            params = {'_': str(int(time.time() * 1000))}
            response = requests.post(
                f'{self.base_url}/yiban-web/stu/startAnswerByManMachine.jhtml',
                params=params,
                cookies=self.cookies,
                headers=self.headers,
                data={'courseId': self.course_id},
                verify=False,
                timeout=10
            )
            result = response.json()
            if result.get('isSuccess'):
                return result['data']['roomId']
            else:
                self._log('error', f'开始对战失败: {result}')
                return None
        except Exception as e:
            self._log('error', f'开始对战异常: {str(e)}')
            return None
    
    def _get_first_question(self, room_id):
        """获取第一题"""
        try:
            response = requests.get(
                f'{self.base_url}/yiban-web/stu/toAnswer.jhtml',
                params={'roomId': room_id, 'fightType': '1'},
                cookies=self.cookies,
                headers=self.headers,
                verify=False,
                timeout=10
            )
            # 从HTML中提取题目JSON
            match = re.search(r'{"courseId":.*?}', response.text)
            if match:
                return json.loads(match.group())
            return None
        except Exception as e:
            self._log('error', f'获取第一题异常: {str(e)}')
            return None
    
    def _submit_answer(self, room_id, answer):
        """提交答案"""
        try:
            params = {'_': str(int(time.time() * 1000))}
            response = requests.post(
                f'{self.base_url}/yiban-web/stu/answerByManMachine.jhtml',
                params=params,
                cookies=self.cookies,
                headers=self.headers,
                data={'answer': answer, 'roomId': room_id},
                verify=False,
                timeout=10
            )
            return response.json()
        except Exception as e:
            self._log('error', f'提交答案异常: {str(e)}')
            return None
    
    def _get_fight_result(self, room_id):
        """获取对战结果"""
        try:
            params = {'_': str(int(time.time() * 1000))}
            response = requests.post(
                f'{self.base_url}/yiban-web/stu/findFightResultByRoomId.jhtml',
                params=params,
                cookies=self.cookies,
                headers=self.headers,
                data={'roomId': room_id},
                verify=False,
                timeout=10
            )
            return response.json()
        except Exception as e:
            self._log('error', f'获取结果异常: {str(e)}')
            return None
    
    def _do_fight_round(self):
        """执行一轮对战"""
        # 开始对战
        room_id = self._start_fight()
        if not room_id:
            return False
        
        # 获取第一题
        current_question = self._get_first_question(room_id)
        if not current_question:
            return False
        
        # 处理5道题
        for i in range(5):
            with self._lock:
                if self._stop_event.is_set():
                    return False
                while self._pause_event.is_set():
                    time.sleep(0.5)
                    if self._stop_event.is_set():
                        return False
            
            subject_id = str(current_question.get('subjectId') or current_question.get('id', ''))
            
            # 检查题目是否已在题库中
            if subject_id in self.tiku_data:
                # 使用题库中的答案
                answer = self.tiku_data[subject_id]
                self.skipped_count += 1
                self._log('info', f'题目已存在，使用题库答案 | 已收集: {self.collected_count} | 已跳过: {self.skipped_count}')
            else:
                # 新题目，先随便答一个（A），从返回结果中获取正确答案
                answer = 'A'
                self._log('info', f'新题目，尝试获取答案...')
            
            # 提交答案
            result = self._submit_answer(room_id, answer)
            if not result or 'data' not in result:
                return False
            
            # 如果是新题目，保存正确答案
            if subject_id not in self.tiku_data:
                correct_answer = result['data'].get('subjectCorrect', '')
                if correct_answer:
                    # 构建题目数据
                    question_data = {
                        'id': subject_id,
                        'courseId': self.course_id,
                        'subType': current_question.get('subType', ''),
                        'optionCount': current_question.get('optionCount', ''),
                        'subDescript': current_question.get('subDescript', ''),
                        'option0': current_question.get('option0', ''),
                        'option1': current_question.get('option1', ''),
                        'option2': current_question.get('option2', ''),
                        'option3': current_question.get('option3', ''),
                        'answer': correct_answer
                    }
                    
                    if self._save_question(question_data):
                        self.collected_count += 1
                        self._log('success', f'✓ 收集到新题: {correct_answer} | 已收集: {self.collected_count}')
                        self._emit_progress()
            
            # 获取下一题
            if i < 4:  # 还有下一题
                next_subject = result['data'].get('subject')
                if next_subject:
                    current_question = next_subject
                else:
                    break
            
            # 随机休眠
            time.sleep(random.randint(4, 10))
        
        # 获取对战结果
        self._get_fight_result(room_id)
        self.fight_count += 1
        return True
    
    def auto_collect(self, max_rounds=0):
        """自动收集循环
        
        Args:
            max_rounds: 最大对战轮数，0表示无限
        """
        self.is_running = True
        TaskModel.update_status(self.task_id, 'running')
        self._log('info', f'开始AI对战收集，目标: {max_rounds if max_rounds > 0 else "无限"}轮')
        
        try:
            if max_rounds <= 0:
                # 无限对战
                while not self._stop_event.is_set():
                    if self._pause_event.is_set():
                        time.sleep(0.5)
                        continue
                    
                    success = self._do_fight_round()
                    if not success:
                        self._log('warning', '对战失败，5秒后重试...')
                        time.sleep(5)
                        continue
                    
                    # 对战间隔
                    time.sleep(random.randint(2, 5))
            else:
                # 指定轮数
                for i in range(max_rounds):
                    if self._stop_event.is_set():
                        break
                    
                    while self._pause_event.is_set():
                        time.sleep(0.5)
                        if self._stop_event.is_set():
                            break
                    
                    if self._stop_event.is_set():
                        break
                    
                    success = self._do_fight_round()
                    if not success:
                        self._log('warning', '对战失败，5秒后重试...')
                        time.sleep(5)
                        continue
                    
                    # 对战间隔
                    time.sleep(random.randint(2, 5))
            
            if not self._stop_event.is_set():
                TaskModel.update_status(self.task_id, 'completed')
                self._log('info', f'收集完成！共进行 {self.fight_count} 轮对战，收集 {self.collected_count} 道新题')
            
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
            'fights': self.fight_count,
            'total': self.collected_count + self.skipped_count
        })
