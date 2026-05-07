import json
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

from .database import DatabaseConnection, Repository
from .models import Transaction


class APIHandler(BaseHTTPRequestHandler):
    repo = None
    ledger_id = 1

    def _send_json(self, data, status=200):
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(json.dumps(data, ensure_ascii=False).encode('utf-8'))

    def _read_body(self):
        length = int(self.headers.get('Content-Length', 0))
        return json.loads(self.rfile.read(length).decode('utf-8')) if length else {}

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()

    def do_POST(self):
        parsed = urlparse(self.path)
        if parsed.path == '/api/transaction':
            self._create_transaction()
        else:
            self._send_json({'error': 'Not found'}, 404)

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == '/api/accounts':
            self._list_accounts()
        elif parsed.path == '/api/balance':
            self._get_balance()
        else:
            self._send_json({'error': 'Not found'}, 404)

    def _create_transaction(self):
        try:
            data = self._read_body()
            txn = Transaction(
                ledger_id=self.ledger_id,
                account_id=data['account_id'],
                to_account_id=data.get('to_account_id'),
                category_id=data.get('category_id'),
                type=data.get('type', 'expense'),
                amount=float(data['amount']),
                transaction_date=data.get('transaction_date', ''),
                description=data.get('description', '')
            )
            result = self.repo.create_transaction(txn)
            self._send_json({
                'id': result.id,
                'type': result.type,
                'amount': result.amount,
                'transaction_date': result.transaction_date,
                'description': result.description
            }, 201)
        except Exception as e:
            self._send_json({'error': str(e)}, 400)

    def _list_accounts(self):
        accounts = self.repo.get_accounts_by_ledger(self.ledger_id)
        self._send_json([
            {'id': a.id, 'name': a.name, 'type': a.type, 'balance': a.current_balance}
            for a in accounts
        ])

    def _get_balance(self):
        params = parse_qs(urlparse(self.path).query)
        total = self.repo.get_total_assets(self.ledger_id)
        accounts = self.repo.get_accounts_by_ledger(self.ledger_id)
        result = {'total': total, 'accounts': []}
        if 'account_id' in params:
            aid = int(params['account_id'][0])
            for a in accounts:
                if a.id == aid:
                    result['accounts'].append({
                        'id': a.id, 'name': a.name, 'balance': a.current_balance
                    })
                    break
        else:
            result['accounts'] = [
                {'id': a.id, 'name': a.name, 'balance': a.current_balance}
                for a in accounts
            ]
        self._send_json(result)

    def log_message(self, format, *args):
        pass


class ApiServer:
    def __init__(self, repo: Repository, ledger_id: int = 1, host: str = '127.0.0.1', port: int = 8712):
        self.repo = repo
        self.ledger_id = ledger_id
        self.host = host
        self.port = port
        self._server = None
        self._thread = None

    def start(self):
        APIHandler.repo = self.repo
        APIHandler.ledger_id = self.ledger_id
        self._server = HTTPServer((self.host, self.port), APIHandler)
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()

    def stop(self):
        if self._server:
            self._server.shutdown()
