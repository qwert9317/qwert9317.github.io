#!/usr/bin/env python3
"""Send approved social posts in _social/ to Buffer (LinkedIn, X, Instagram).

Each _social/*.md file has YAML front matter (see _social/README.md).
Only files with `status: approved` are sent. Each (file, channel) pair is sent
once; sent ids are kept in _social/.sent.json so re-runs never double-post.

Env:
  BUFFER_API_KEY              Buffer personal API key (repo secret)
  BUFFER_CHANNEL_LINKEDIN     Buffer channel id per network (repo variables)
  BUFFER_CHANNEL_X
  BUFFER_CHANNEL_INSTAGRAM
  BUFFER_MODE                 draft (default) | queue
  SITE_URL                    e.g. https://qwert9317.github.io
  DRY_RUN                     "1" prints what would be sent
"""
import json
import os
import pathlib
import sys
import urllib.request

import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
SOCIAL = ROOT / "_social"
STATE = SOCIAL / ".sent.json"
API = "https://api.buffer.com"
CHANNELS = ("linkedin", "x", "instagram")
X_LIMIT = 280

MUTATION = """
mutation CreatePost($input: CreatePostInput!) {
  createPost(input: $input) {
    ... on PostActionSuccess { post { id status } }
    ... on MutationError { message }
  }
}
"""


def front_matter(path):
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---"):
        return None
    parts = text.split("---", 2)
    if len(parts) < 3:
        return None
    return yaml.safe_load(parts[1]) or {}


def post_text(entry):
    if isinstance(entry, dict):
        return (entry.get("text") or "").strip()
    return (entry or "").strip()


def build_input(channel, entry, meta, channel_id, mode, site_url):
    text = post_text(entry)
    blog_url = meta.get("blog_url")
    if blog_url and channel != "instagram" and "{blog_url}" in text:
        text = text.replace("{blog_url}", site_url + blog_url if blog_url.startswith("/") else blog_url)
    data = {"text": text, "channelId": channel_id, "schedulingType": "automatic", "mode": "addToQueue"}
    if mode == "draft":
        data["saveToDraft"] = True
    elif meta.get("publish_at"):
        data["mode"] = "customScheduled"
        data["dueAt"] = str(meta["publish_at"])
    images = entry.get("images", []) if isinstance(entry, dict) else []
    if isinstance(entry, dict) and entry.get("image"):
        images = [entry["image"]] + list(images)
    if images:
        data["assets"] = [{"image": {"url": site_url + u if u.startswith("/") else u}} for u in images]
    return data


def problems(channel, data):
    out = []
    if not data["text"]:
        out.append("empty text")
    if channel == "x" and len(data["text"]) > X_LIMIT:
        out.append(f"X text is {len(data['text'])} chars (> {X_LIMIT})")
    if channel == "instagram" and not data.get("assets"):
        out.append("Instagram needs an image")
    return out


def send(api_key, data):
    body = json.dumps({"query": MUTATION, "variables": {"input": data}}).encode()
    req = urllib.request.Request(
        API, data=body, headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        payload = json.load(resp)
    if payload.get("errors"):
        raise RuntimeError(json.dumps(payload["errors"], ensure_ascii=False))
    result = payload["data"]["createPost"]
    if "message" in result and "post" not in result:
        raise RuntimeError(result["message"])
    return result["post"]


def main():
    dry = os.environ.get("DRY_RUN") == "1"
    mode = os.environ.get("BUFFER_MODE", "draft").strip() or "draft"
    site_url = os.environ.get("SITE_URL", "https://qwert9317.github.io").rstrip("/")
    api_key = os.environ.get("BUFFER_API_KEY", "")
    if not api_key and not dry:
        print("BUFFER_API_KEY is not set; nothing sent.")
        return 0
    state = json.loads(STATE.read_text()) if STATE.exists() else {}
    failed = False
    for path in sorted(SOCIAL.glob("*.md")):
        if path.name.startswith("_") or path.name == "README.md":
            continue
        meta = front_matter(path)
        if not meta or meta.get("status") != "approved":
            continue
        done = state.setdefault(path.name, {})
        for channel, entry in (meta.get("channels") or {}).items():
            if channel not in CHANNELS or channel in done or not entry:
                continue
            channel_id = os.environ.get(f"BUFFER_CHANNEL_{channel.upper()}", "")
            if not channel_id:
                print(f"skip {path.name}/{channel}: BUFFER_CHANNEL_{channel.upper()} not set")
                continue
            data = build_input(channel, entry, meta, channel_id, mode, site_url)
            issues = problems(channel, data)
            if issues:
                print(f"FAIL {path.name}/{channel}: {'; '.join(issues)}")
                failed = True
                continue
            if dry:
                print(f"would send {path.name}/{channel} ({mode}):\n{json.dumps(data, ensure_ascii=False, indent=2)}")
                continue
            try:
                post = send(api_key, data)
            except Exception as exc:  # report and keep going with other posts
                print(f"FAIL {path.name}/{channel}: {exc}")
                failed = True
                continue
            done[channel] = {"id": post["id"], "status": post.get("status"), "mode": mode}
            print(f"sent {path.name}/{channel} -> Buffer {post['id']} ({post.get('status')})")
    state = {k: v for k, v in state.items() if v}
    if not dry:
        STATE.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
