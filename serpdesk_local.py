#!/usr/bin/env python3
import argparse
import hmac
import json
import mimetypes
import secrets
import socket
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
OLLAMA = "http://127.0.0.1:11434"
FILES = {
    "/SerpDesk.html",
    "/manifest.webmanifest",
    "/sw.js",
    "/icone192.png",
    "/icone512.png",
    "/SerpDesk.ico",
}
MODEL_LOCK = threading.Lock()


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, _format, *_args):
        pass

    def reply(self, status, value):
        body = json.dumps(value, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def origin_is_local(self):
        origin = self.headers.get("Origin")
        return not origin or origin == "http://" + self.headers.get("Host", "")

    def authorized(self):
        if not self.server.pairing_code:
            return True
        provided = self.headers.get("Authorization", "")
        expected = "Bearer " + self.server.pairing_code
        return hmac.compare_digest(provided, expected)

    def api_allowed(self):
        if not self.origin_is_local():
            self.reply(403, {"error": "A solicitação precisa vir desta página do SerpDesk."})
            return False
        if not self.authorized():
            self.reply(401, {"error": "Código de conexão incorreto. Confira o código no PC."})
            return False
        return True

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/api/health":
            if not self.api_allowed():
                return
            try:
                with urlopen(OLLAMA + "/api/tags", timeout=4) as response:
                    data = json.loads(response.read())
                models = [
                    model.get("name") or model.get("model")
                    for model in data.get("models", [])
                    if model.get("name") or model.get("model")
                ]
                self.reply(200, {"ok": True, "models": models})
            except (HTTPError, URLError, TimeoutError, OSError, ValueError):
                self.reply(503, {"error": "Não encontrei o Ollama aberto no PC."})
            return

        if path in ("", "/"):
            path = "/SerpDesk.html"
        if path not in FILES:
            self.reply(404, {"error": "Arquivo não encontrado."})
            return
        try:
            body = (ROOT / path.lstrip("/")).read_bytes()
        except OSError:
            self.reply(404, {"error": "Arquivo não encontrado."})
            return
        content_type = mimetypes.guess_type(path)[0] or "application/octet-stream"
        if content_type.startswith("text/") or path.endswith((".html", ".webmanifest")):
            content_type += "; charset=utf-8"
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if urlsplit(self.path).path != "/api/chat":
            self.reply(404, {"error": "Endereço não encontrado."})
            return
        if not self.api_allowed():
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self.reply(400, {"error": "Pedido inválido."})
            return
        if length < 1 or length > 65536:
            self.reply(413, {"error": "A conversa está grande demais para enviar."})
            return
        try:
            data = json.loads(self.rfile.read(length))
        except (json.JSONDecodeError, UnicodeDecodeError):
            self.reply(400, {"error": "Não consegui ler a mensagem."})
            return

        model = data.get("model") if isinstance(data, dict) else None
        messages = data.get("messages") if isinstance(data, dict) else None
        mode = data.get("mode") if isinstance(data, dict) else None
        if not isinstance(model, str) or not isinstance(messages, list) or len(messages) > 20:
            self.reply(400, {"error": "Modelo ou histórico da conversa inválido."})
            return
        try:
            with urlopen(OLLAMA + "/api/tags", timeout=4) as response:
                installed = json.loads(response.read()).get("models", [])
            model_names = {item.get("name") or item.get("model") for item in installed}
        except (HTTPError, URLError, TimeoutError, OSError, ValueError):
            self.reply(503, {"error": "Não encontrei o Ollama aberto no PC."})
            return
        if model not in model_names:
            self.reply(400, {"error": "Esse modelo não está baixado no Ollama deste PC."})
            return

        clean_messages = []
        total_chars = 0
        for message in messages:
            if not isinstance(message, dict) or message.get("role") not in ("user", "assistant"):
                self.reply(400, {"error": "Histórico da conversa inválido."})
                return
            text = message.get("content")
            if not isinstance(text, str) or not text.strip() or len(text) > 4000:
                self.reply(400, {"error": "Uma mensagem está vazia ou longa demais."})
                return
            total_chars += len(text)
            clean_messages.append({"role": message["role"], "content": text})
        if total_chars > 12000 or not any(item["role"] == "user" for item in clean_messages):
            self.reply(413, {"error": "Envie uma mensagem para começar uma conversa menor."})
            return

        if not MODEL_LOCK.acquire(blocking=False):
            self.reply(429, {"error": "O modelo já está respondendo outra mensagem. Tente de novo em instantes."})
            return
        system = (
            "Você é o assistente-gato do SerpDesk. Responda em português brasileiro, "
            "com clareza, gentileza e frases diretas."
        )
        if mode == "tasks":
            system += (
                " Ajude a planejar tarefas e explique passos. Você não controla o computador, "
                "não acessa arquivos ou calendário e não deve afirmar que executou ações."
            )
        payload = {
            "model": model,
            "messages": [{"role": "system", "content": system}] + clean_messages[-20:],
            "stream": False,
            "options": {"num_ctx": 4096, "num_predict": 512},
        }
        try:
            request = Request(
                OLLAMA + "/api/chat",
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
            )
            with urlopen(request, timeout=180) as response:
                result = json.loads(response.read())
            answer = result.get("message", {}).get("content", "").strip()
            if not answer:
                self.reply(502, {"error": "O modelo não retornou uma resposta. Tente outra mensagem."})
            else:
                self.reply(200, {"answer": answer})
        except HTTPError:
            self.reply(502, {"error": "O Ollama não conseguiu responder. Confira se o modelo baixou corretamente."})
        except (URLError, TimeoutError, OSError):
            self.reply(503, {"error": "O Ollama parou de responder. Confira se ele está aberto no PC."})
        except (ValueError, AttributeError):
            self.reply(502, {"error": "A resposta do modelo veio em um formato inesperado."})
        finally:
            MODEL_LOCK.release()


def local_ip():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("192.0.2.1", 1))
        return sock.getsockname()[0]
    except OSError:
        return "IP-DO-PC"
    finally:
        sock.close()


def main():
    parser = argparse.ArgumentParser(description="Servidor local do assistente do SerpDesk.")
    parser.add_argument("--lan", action="store_true", help="Permite conexão do celular pela rede local.")
    parser.add_argument("--port", type=int, default=8765, help="Porta HTTP (padrão: 8765).")
    args = parser.parse_args()
    if not 1024 <= args.port <= 65535:
        parser.error("A porta precisa estar entre 1024 e 65535.")

    server = ThreadingHTTPServer(("0.0.0.0" if args.lan else "127.0.0.1", args.port), Handler)
    server.daemon_threads = True
    server.pairing_code = secrets.token_urlsafe(18) if args.lan else None
    print("SerpDesk local: http://127.0.0.1:{}/SerpDesk.html".format(args.port))
    if args.lan:
        print("Celular na mesma Wi-Fi: http://{}:{}/SerpDesk.html".format(local_ip(), args.port))
        print("Código temporário do celular: {}".format(server.pairing_code))
        print("Use somente em uma rede Wi-Fi confiável. A conexão local não é criptografada.")
    print("Para parar o servidor, pressione Ctrl+C.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServidor SerpDesk encerrado.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
