import sys, pathlib, unittest, tempfile, os, json
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from llama_model_router.core import Router, classify_task, to_openai_response, openai_to_messages
class T(unittest.TestCase):
    def test_classify(self):
        self.assertEqual(classify_task("fix this python function bug"), "code")
        self.assertEqual(classify_task("describe this image"), "vision")
        self.assertEqual(classify_task("write a blog post about goats"), "write")
        self.assertEqual(classify_task("hello there"), "chat")
    def test_choose_respects_installed(self):
        r = Router(transport=lambda m, msgs: "ok")
        task, model = r.choose("write code", available=["llama3.1:8b"])
        self.assertEqual(model, "llama3.1:8b")
    def test_fallback_and_log(self):
        calls = []
        def flaky(model, messages):
            calls.append(model)
            if len(calls) == 1: raise OSError("model not pulled")
            return "second try"
        with tempfile.TemporaryDirectory() as d:
            log = os.path.join(d, "log.jsonl")
            r = Router(transport=flaky, log_path=log)
            out = r.chat([{"role": "user", "content": "hello"}])
            self.assertEqual(out["content"], "second try")
            rows = [json.loads(x) for x in open(log)]
            self.assertEqual([row["ok"] for row in rows], [False, True])
            self.assertEqual(rows[0]["cost_usd"], 0.0)
    def test_openai_shapes(self):
        resp = to_openai_response({"model": "llama3.2:3b", "content": "yo"})
        self.assertEqual(resp["choices"][0]["message"]["content"], "yo")
        self.assertEqual(openai_to_messages({"prompt": "hi"})[0]["content"], "hi")
if __name__ == "__main__": unittest.main()
