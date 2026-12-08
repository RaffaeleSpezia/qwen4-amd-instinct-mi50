"""Replay the archived, neutral inventory request once through the production gateway."""
import hashlib
import json
from pathlib import Path
import time

import httpx


run = Path(__file__).resolve().parent
base = run.parents[3]
previous = run.parent / "20261207-opencode-italiano"
receipt = json.loads((previous / "direct-receipt.json").read_text())
original_id = receipt["headers"]["x-request-id"]
raw = (base / "logs/requests" / original_id / "request.json").read_bytes()
assert json.loads(raw) == json.loads((previous / "direct-request.json").read_text())
assert json.loads(raw)["seed"] == 42


def save(name, value):
    (run / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")


(run / "request.json").write_bytes(raw)
headers = {"Authorization": "Bearer " + (base / "config/api-key").read_text().strip(),
           "Content-Type": "application/json"}
with httpx.Client(base_url="http://127.0.0.1:18080", timeout=None, trust_env=False, headers=headers) as client:
    start = time.monotonic()
    with client.stream("POST", "/v1/chat/completions", content=raw) as response:
        save("receipt.json", {"status":response.status_code,"request_id":response.headers.get("x-request-id"),
                              "before_request_id":original_id,"request_sha256":hashlib.sha256(raw).hexdigest()})
        with (run / "response.sse").open("xb") as stream:
            for block in response.iter_bytes():
                stream.write(block)
                stream.flush()
        response.raise_for_status()
    wall = time.monotonic() - start

message = {"content":"", "reasoning_content":""}
finish, timings, usage = [], None, None
for line in (run / "response.sse").read_text().splitlines():
    if not line.startswith("data: ") or line == "data: [DONE]":
        continue
    event = json.loads(line[6:])
    if event.get("error"):
        raise RuntimeError(event["error"])
    timings = event.get("timings") or timings
    usage = event.get("usage") or usage
    for choice in event.get("choices", []):
        for field in message:
            message[field] += choice.get("delta", {}).get(field) or ""
        if choice.get("finish_reason"):
            finish.append(choice["finish_reason"])
save("message.json",message)
save("result.json",{"finish_reasons":finish,"timings":timings,"usage":usage,
                    "gateway_wall_seconds_including_load":wall})
assert finish == ["stop"] and message["content"] and timings and usage
state = json.loads((base / "state/mi50-effective.json").read_text())
assert state["model"]["serving"]["vulkan_integer_dot_product"] is False
assert state["environment"]["GGML_VK_DISABLE_INTEGER_DOT_PRODUCT"] == "1"
save("runner-effective.json", {k:state[k] for k in ("time","command","environment","runtime","kv_profile","kv_device")})
print(json.dumps({"finish":finish, "predicted_per_second":timings["predicted_per_second"]}))
