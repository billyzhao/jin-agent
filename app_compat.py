#!/usr/bin/env python3
"""
金渐成数字分身 - 后端（多线程版）
只依赖Python标准库，兼容Python 3.6+
"""
from http.server import HTTPServer, BaseHTTPRequestHandler
import socketserver
import json
import urllib.request
import urllib.error
import os
import sys
import threading

# 加载系统提示词
PROMPT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'system_prompt.md')
with open(PROMPT_PATH, 'r', encoding='utf-8') as f:
    SYSTEM_PROMPT = f.read()

DEEPSEEK_API_KEY = os.environ.get('DEEPSEEK_API_KEY', '')
DEEPSEEK_API_URL = 'https://api.deepseek.com/v1/chat/completions'
DEEPSEEK_MODEL = os.environ.get('DEEPSEEK_MODEL', 'deepseek-chat')

# 对话历史存储（加锁防止多线程竞争）
conversations = {}
_history_lock = threading.Lock()

# 全局请求锁：DeepSeek 单 key 并发有限，串行调用 API 更稳
_api_lock = threading.Lock()


class Handler(BaseHTTPRequestHandler):
    # 每个连接最多等30秒，防止因网络异常导致线程永久卡死
    timeout = 60
    daemon_threads = True

    def do_GET(self):
        if self.path == '/' or self.path == '/index.html':
            self.send_file('index.html', 'text/html; charset=utf-8')
        elif self.path == '/api/status':
            self.send_json({
                'api_configured': bool(DEEPSEEK_API_KEY),
                'model': DEEPSEEK_MODEL,
                'prompt_length': len(SYSTEM_PROMPT)
            })
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        if self.path == '/api/chat':
            self.handle_chat()
        elif self.path == '/api/clear':
            data = self.read_json()
            sid = data.get('session_id', 'default')
            with _history_lock:
                conversations.pop(sid, None)
            self.send_json({'status': 'ok'})
        else:
            self.send_response(404)
            self.end_headers()

    def handle_chat(self):
        try:
            data = self.read_json()
            user_message = data.get('message', '')
            session_id = data.get('session_id', 'default')

            with _history_lock:
                if session_id not in conversations:
                    conversations[session_id] = []
                history = conversations[session_id]
                history.append({'role': 'user', 'content': user_message})

            # 串行调用DeepSeek API（单key并发受限）
            with _api_lock:
                reply = self.call_deepseek(history)

            with _history_lock:
                history.append({'role': 'assistant', 'content': reply})
                if len(history) > 40:
                    conversations[session_id] = history[-40:]

            self.send_json({'reply': reply, 'session_id': session_id})
        except Exception as e:
            self.send_json({'reply': '出错了: ' + str(e)}, status=500)

    def call_deepseek(self, history):
        messages = [{'role': 'system', 'content': SYSTEM_PROMPT}] + history
        payload = {
            'model': DEEPSEEK_MODEL,
            'messages': messages,
            'temperature': 0.8,
            'max_tokens': 2000,
            'stream': False
        }
        req = urllib.request.Request(
            DEEPSEEK_API_URL,
            data=json.dumps(payload).encode('utf-8'),
            headers={
                'Content-Type': 'application/json',
                'Authorization': 'Bearer ' + DEEPSEEK_API_KEY
            },
            method='POST'
        )
        try:
            with urllib.request.urlopen(req, timeout=90) as resp:
                result = json.loads(resp.read().decode('utf-8'))
            return result['choices'][0]['message']['content']
        except urllib.error.HTTPError as e:
            body = e.read().decode('utf-8', errors='ignore')
            return 'API调用失败: ' + body[:300]
        except Exception as e:
            return '出错了: ' + str(e)

    def send_file(self, path, content_type):
        try:
            filepath = os.path.join(os.path.dirname(os.path.abspath(__file__)), path)
            with open(filepath, 'rb') as f:
                content = f.read()
            self.send_response(200)
            self.send_header('Content-Type', content_type)
            self.send_header('Content-Length', len(content))
            self.end_headers()
            self.wfile.write(content)
        except:
            self.send_response(404)
            self.end_headers()

    def send_json(self, data, status=200):
        body = json.dumps(data, ensure_ascii=False).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', len(body))
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(body)

    def read_json(self):
        length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(length) if length > 0 else b'{}'
        return json.loads(body.decode('utf-8'))

    def log_message(self, fmt, *args):
        pass  # 静默日志

    def handle_error(self, request, client_address):
        pass  # 屏蔽客户端断开产生的堆栈


class ThreadingHTTPServer(socketserver.ThreadingMixIn, HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 9002))
    server = ThreadingHTTPServer(('0.0.0.0', port), Handler)
    print('金渐成数字分身启动中...')
    print('访问: http://0.0.0.0:{}'.format(port))
    print('Python版本: {}'.format(sys.version))
    server.serve_forever()
