# Task routing across local Ollama models + OpenAI-compatible translation.
import json, time, urllib.request

ROUTES = {
    "code":     ["qwen2.5-coder:7b", "codellama:7b", "llama3.1:8b", "llama3.2:3b"],
    "vision":   ["llava:7b", "llama3.2:3b"],
    "embed":    ["nomic-embed-text"],
    "write":    ["llama3.1:8b", "mistral:7b", "llama3.2:3b"],
    "research": ["llama3.1:8b", "mistral:7b", "llama3.2:3b"],
    "chat":     ["llama3.2:3b", "mistral:7b", "llama3.1:8b", "llama3.2:1b"],
}
KEYWORDS = {
    "code": ["code", "function", "bug", "python", "javascript", "typescript", "sql", "regex", "compile", "stack trace", "refactor", "api endpoint"],
    "vision": ["image", "photo", "picture", "screenshot", "look at", "describe this"],
    "embed": ["embed", "embedding", "vector", "semantic search"],
    "write": ["write", "essay", "poem", "caption", "headline", "rewrite", "blog post", "email to"],
    "research": ["research", "compare", "analyse", "analyze", "summarise", "summarize", "explain why", "pros and cons"],
}
def classify_task(text):
    t = (text or "").lower()
    best, score = "chat", 0
    for task, words in KEYWORDS.items():
        s = sum(1 for w in words if w in t)
        if s > score: best, score = task, s
    return best

class Router:
    def __init__(self, base_url="http://localhost:11434", transport=None, log_path=None, routes=None):
        self.base_url = base_url.rstrip("/"); self.transport = transport
        self.log_path = log_path; self.routes = routes or ROUTES
    def candidates(self, task, available=None):
        models = self.routes.get(task, self.routes["chat"])
        if available is not None:
            installed = [m for m in models if m in available]
            return installed or models[:1]
        return list(models)
    def choose(self, text="", task=None, available=None):
        task = task or classify_task(text)
        return task, self.candidates(task, available)[0]
    def _call(self, model, messages):
        if self.transport: return self.transport(model, messages)
        req = urllib.request.Request(self.base_url + "/api/chat",
            data=json.dumps({"model": model, "messages": messages, "stream": False}).encode(),
            headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=600) as r:
            data = json.loads(r.read().decode())
        return (data.get("message") or {}).get("content", "")
    def chat(self, messages, task=None, available=None):
        text = messages[-1]["content"] if messages else ""
        task = task or classify_task(text)
        errors = []
        for model in self.candidates(task, available):
            start = time.time()
            try:
                reply = self._call(model, messages)
                self._log(task, model, time.time() - start, True)
                return {"task": task, "model": model, "content": reply}
            except Exception as e:
                errors.append(f"{model}: {e}")
                self._log(task, model, time.time() - start, False)
        raise RuntimeError("all routed models failed: " + "; ".join(errors))
    def _log(self, task, model, seconds, ok):
        if not self.log_path: return
        with open(self.log_path, "a") as f:
            f.write(json.dumps({"ts": int(time.time()), "task": task, "model": model,
                                "seconds": round(seconds, 3), "ok": ok, "cost_usd": 0.0}) + "\n")

def openai_to_messages(payload):
    return payload.get("messages") or [{"role": "user", "content": payload.get("prompt", "")}]
def to_openai_response(result):
    return {"id": "chatcmpl-local", "object": "chat.completion", "created": int(time.time()),
            "model": result["model"],
            "choices": [{"index": 0, "finish_reason": "stop",
                         "message": {"role": "assistant", "content": result["content"]}}],
            "usage": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}}
