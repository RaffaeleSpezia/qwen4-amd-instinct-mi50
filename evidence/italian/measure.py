"""Archive native Chat Completions requests, responses and runtime counters."""
import json
from pathlib import Path
import time

import httpx

ROOT = Path(__file__).resolve().parent
BASE = ROOT.parents[3]
MODEL = "qwen4-35b-a3b-abliterated"


def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")


def client():
    key = (BASE / "config/api-key").read_text().strip()
    return httpx.Client(base_url="http://127.0.0.1:18084", headers={"Authorization": "Bearer " + key},
                        timeout=None, trust_env=False)


def settings(temp):
    return dict(model=MODEL, temperature=temp, top_p=0.95, top_k=20, min_p=0,
                repeat_penalty=1, presence_penalty=0, seed=42, reasoning_effort="high",
                stream=True, stream_options={"include_usage": True}, id_slot=0)


def perform(c, directory, body):
    directory = Path(directory)
    directory.mkdir(exist_ok=False, parents=True)
    data = json.dumps(body, ensure_ascii=False, allow_nan=False).encode()
    (directory / "request.json").write_bytes(data)
    save(directory / "instance.json", json.loads((ROOT / "active.json").read_text()))
    rendered = c.post("/apply-template", json=body)
    (directory / "template-response.json").write_bytes(rendered.content)
    token_response = c.post("/v1/chat/completions/input_tokens", json=body)
    (directory / "input-tokens.json").write_bytes(token_response.content)
    start = time.monotonic()
    reasoning, content, timings, usage = [], [], {}, {}
    finish = first_reasoning = first_content = None
    done = False
    try:
        with (directory / "response.sse").open("wb") as stream, c.stream(
                "POST", "/v1/chat/completions", content=data, headers={"Content-Type": "application/json"}) as res:
            save(directory / "http.json", {"status": res.status_code, "started_unix": time.time()})
            if res.is_error:
                stream.write(res.read())
                res.raise_for_status()
            for line in res.iter_lines():
                stream.write((line + "\n").encode())
                stream.flush()
                if not line.startswith("data:"):
                    continue
                payload = line[5:].strip()
                if payload == "[DONE]":
                    done = True
                    continue
                event = json.loads(payload)
                if event.get("error"):
                    raise RuntimeError(event["error"])
                timings.update(event.get("timings") or {})
                usage.update(event.get("usage") or {})
                for choice in event.get("choices", []):
                    delta = choice.get("delta") or {}
                    if delta.get("reasoning_content"):
                        if first_reasoning is None:
                            first_reasoning = time.monotonic() - start
                        reasoning.append(delta["reasoning_content"])
                    if delta.get("content"):
                        if first_content is None:
                            first_content = time.monotonic() - start
                        content.append(delta["content"])
                    finish = choice.get("finish_reason") or finish
    except Exception as exc:
        save(directory / "error.json", {"type": type(exc).__name__, "message": str(exc)})
        raise
    finally:
        result = dict(content="".join(content), reasoning="".join(reasoning), timings=timings, usage=usage,
                      finish=finish, done=done, elapsed_s=time.monotonic() - start,
                      first_reasoning_s=first_reasoning, first_content_s=first_content)
        save(directory / "result.json", result)
    if not done or finish != "stop" or not result["content"]:
        raise RuntimeError(f"Risposta incompleta in {directory}")
    return result
