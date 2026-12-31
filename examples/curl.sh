#!/usr/bin/env bash
# llama-router serve --port 4011   (in another terminal)
curl -s http://localhost:4011/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"model":"auto","messages":[{"role":"user","content":"Write a haiku about rain"}]}'
