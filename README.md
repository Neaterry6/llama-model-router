# llama-model-router

[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/downloads/) [![Ollama](https://img.shields.io/badge/runs%20on-Ollama-black.svg)](https://ollama.com) [![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE) [![No dependencies](https://img.shields.io/badge/dependencies-none-brightgreen.svg)](pyproject.toml)

**One endpoint, many local models.** The router reads your prompt, classifies the task (code / vision / write / research / embed / chat), sends it to the best local Ollama model for that job, falls back down the list if a model is missing or errors, and logs latency. Local inference costs **$0** - the log proves it.

It also serves an **OpenAI-compatible proxy**, so tools that speak the OpenAI API can talk to your local Llama setup unchanged.

## Quickstart

```bash
ollama pull llama3.2:3b && ollama pull qwen2.5-coder:7b && ollama pull llama3.1:8b
pip install git+https://github.com/Neaterry6/llama-model-router

llama-router route "fix this python function"     # task=code model=qwen2.5-coder:7b
llama-router ask "Write a caption for a sunset photo"
llama-router models                                # the routing table
llama-router --mock ask "hello"                    # demo, no server needed
```

## OpenAI-compatible proxy

```bash
llama-router serve --port 4011
curl -s http://localhost:4011/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"model":"auto","messages":[{"role":"user","content":"Write a haiku about rain"}]}'
```

Point any OpenAI client at `base_url=http://localhost:4011/v1` with any dummy API key. `GET /health` and `GET /v1/models` included. Add `"task": "code"` to a request to force a route.

## Routing table

| Task | Models tried in order |
|---|---|
| code | qwen2.5-coder:7b, codellama:7b, llama3.1:8b, llama3.2:3b |
| vision | llava:7b, llama3.2:3b |
| embed | nomic-embed-text |
| write / research | llama3.1:8b, mistral:7b, llama3.2:3b |
| chat | llama3.2:3b, mistral:7b, llama3.1:8b, llama3.2:1b |

Small models answer chat fast; big models only wake up for work that needs them - that is the whole trick for modest hardware. Every call appends to `router-log.jsonl` (task, model, seconds, ok, `cost_usd: 0.0`).

## The Llama / Ollama suite

| Repo | What it does |
|---|---|
| [ollama-agent-setup](https://github.com/Neaterry6/ollama-agent-setup) | Install Ollama, pick models for your RAM, custom agent Modelfiles, Docker |
| [llama-agent-cli](https://github.com/Neaterry6/llama-agent-cli) | Chat + agent CLI with tools and memory, powered by Ollama |
| [llama-model-router](https://github.com/Neaterry6/llama-model-router) | Route tasks to the right local model, OpenAI-compatible proxy |
| [llama-rag-setup](https://github.com/Neaterry6/llama-rag-setup) | Chat with your own docs - local embeddings + retrieval |

Start with **ollama-agent-setup**, then add the others as you need them.

## Development

```bash
python3 -m unittest discover -s tests -v   # mock Ollama, no server needed
```

MIT licensed.
