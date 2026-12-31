import argparse, json, os, sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from .core import Router, ROUTES, openai_to_messages, to_openai_response

def make_handler(router):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def _send(self, code, obj):
            body = json.dumps(obj).encode()
            self.send_response(code); self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
        def do_GET(self):
            if self.path == "/health": self._send(200, {"ok": True, "routes": list(ROUTES)})
            elif self.path == "/v1/models":
                data = [{"id": m, "object": "model"} for models in ROUTES.values() for m in models]
                self._send(200, {"object": "list", "data": data})
            else: self._send(404, {"error": "not found"})
        def do_POST(self):
            if self.path != "/v1/chat/completions": return self._send(404, {"error": "not found"})
            try:
                payload = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
                result = router.chat(openai_to_messages(payload), task=payload.get("task"))
                self._send(200, to_openai_response(result))
            except Exception as e:
                self._send(502, {"error": str(e)})
    return H

def main(argv=None):
    ap = argparse.ArgumentParser(prog="llama-router", description="Route tasks to local Ollama models")
    ap.add_argument("--url", default=os.environ.get("OLLAMA_HOST", "http://localhost:11434"))
    ap.add_argument("--log", default="router-log.jsonl")
    ap.add_argument("--mock", action="store_true", help="demo mode, no Ollama server needed")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("route", help="show which model a prompt would use"); r.add_argument("prompt", nargs="+")
    a = sub.add_parser("ask", help="ask, routed automatically"); a.add_argument("prompt", nargs="+")
    sub.add_parser("models", help="show routing table")
    s = sub.add_parser("serve", help="OpenAI-compatible proxy"); s.add_argument("--port", type=int, default=4011)
    args = ap.parse_args(argv)
    transport = (lambda model, messages: f"[mock {model}] {messages[-1]['content'][:60]}") if args.mock else None
    router = Router(args.url, transport=transport, log_path=args.log)
    if args.cmd == "route":
        task, model = router.choose(" ".join(args.prompt)); print(f"task={task} model={model}")
    elif args.cmd == "ask":
        result = router.chat([{"role": "user", "content": " ".join(args.prompt)}])
        print(f"[{result['task']} -> {result['model']}]"); print(result["content"])
    elif args.cmd == "models":
        for task, models in ROUTES.items(): print(f"{task:<9} {' -> '.join(models)}")
    elif args.cmd == "serve":
        print(f"llama-router proxy on http://localhost:{args.port}/v1  (POST /v1/chat/completions)")
        HTTPServer(("127.0.0.1", args.port), make_handler(router)).serve_forever()
    return 0
if __name__ == "__main__":
    sys.exit(main())
