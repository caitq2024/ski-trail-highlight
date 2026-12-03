# AGENTS.md

This repository is an agent skill. If you are an AI coding agent (Codex, Cursor, Claude Code, OpenClaw, Gemini CLI,
Aider, …) and the user asks for a ski trail highlight video / 雪道高光视频 / 滑雪路线动画 / season recap:

1. Read [`SKILL.md`](SKILL.md) and follow its workflow (config → maps → trace/check → stills → render → deliver).
2. Use the scripts in `scripts/`; do not re-implement the renderer.
3. The vision steps mean *you* open the PNGs. If you cannot see images, use `scripts/vlm.py` with the user's own
   OpenAI-compatible endpoint (`SKI_VLM_BASE_URL`, `SKI_VLM_API_KEY`, `SKI_VLM_MODEL`). Never hard-code keys.
4. Never commit trail-map images (`resorts/*/base.jpg`, `resorts/*/original/`) or rendered videos.
5. Text on screen (intro, pros, cons) must be the user's own words.
