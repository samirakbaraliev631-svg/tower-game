# Сервер игры для локальной сети. Запуск: python server.py (index.html должен лежать рядом)
import json, os, socket, threading, time, random
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

HERE = os.path.dirname(os.path.abspath(__file__))
PASSWORD = (os.environ.get('ADMIN_PASSWORD') or input('Придумайте пароль админа для Samir: ')).strip()
PORT = int(os.environ.get('PORT', 8000))
rooms, lock = {}, threading.Lock()

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def send(self, body, kind='application/json'):
        self.send_response(200)
        self.send_header('Content-Type', kind + '; charset=utf-8')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)
    def do_GET(self):
        if self.path.split('?')[0] not in ('/', '/index.html'):
            return self.send_error(404)
        with open(os.path.join(HERE, 'index.html'), 'rb') as f:
            self.send(f.read(), 'text/html')
    def do_POST(self):
        try:
            n = int(self.headers['Content-Length'])
            if n > 200000: return self.send_error(413)
            d = json.loads(self.rfile.read(n))
            with lock:
                out = self.handle_api(d)
            self.send(json.dumps(out).encode())
        except Exception:
            self.send_error(400)
    def handle_api(self, d):
        if self.path == '/login':
            return {'ok': bool(PASSWORD) and d.get('name') == 'Samir' and d.get('password') == PASSWORD}
        room = rooms.setdefault(str(d['room'])[:20], {'peers': {}, 'gifts': [], 'n': 0})
        if self.path == '/gift':
            ok = bool(PASSWORD) and d.get('password') == PASSWORD
            if ok:
                room['n'] += 1
                room['gifts'] = (room['gifts'] + [[room['n'], int(d['slot']), max(0, min(int(d['amount']), 1000000))]])[-30:]
            return {'ok': ok}
        now, pid = time.time(), str(d['id'])[:30]
        if d.get('leave'):
            room['peers'].pop(pid, None)
            return {}
        room['peers'][pid] = (now, d['presence'])
        for k in [k for k, v in room['peers'].items() if now - v[0] > 8]:
            del room['peers'][k]
        return {'peers': [{'peer': k, 'presence': v[1]} for k, v in room['peers'].items()], 'gifts': room['gifts']}

s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
try:
    s.connect(('10.255.255.255', 1)); ip = s.getsockname()[0]
except OSError:
    ip = '127.0.0.1'
print(f'\nИгра запущена. Откройте на всех устройствах: http://{ip}:{PORT}\nНе закрывайте это окно.')
ThreadingHTTPServer(('0.0.0.0', PORT), H).serve_forever()
