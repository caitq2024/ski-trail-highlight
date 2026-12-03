#!/usr/bin/env python3
"""OPTIONAL helper: ask any vision-language model about an image, through an OpenAI-compatible
/chat/completions endpoint. Nothing in the render pipeline needs it. It exists for agents (or plain scripts) that
cannot look at images themselves, e.g. to check a route_check.py overview or to read a trail-map legend.

Configure with environment variables (no key is shipped, nothing is sent anywhere unless you set these):
  SKI_VLM_BASE_URL   e.g. https://api.openai.com/v1 · https://openrouter.ai/api/v1 · http://localhost:11434/v1 (Ollama)
                     · any OpenAI-compatible gateway (vLLM, LiteLLM, DashScope compatible mode, ...)
  SKI_VLM_API_KEY    the key for that endpoint (may be empty for local servers)
  SKI_VLM_MODEL      a model id that accepts images on that endpoint

  vlm.py --image route_check/aranya_overview.png --prompt-file prompts/check_route.md \
         --context "user: A5 流光 from the top of lift 2 to the base"
  vlm.py --image map.jpg --prompt "List every trail name and its colour in the legend."
"""
import argparse, base64, json, mimetypes, os, sys, urllib.request


def ask(prompt, images=(), model=None, base_url=None, api_key=None, max_tokens=1500, timeout=180):
    base_url = (base_url or os.environ.get('SKI_VLM_BASE_URL') or '').rstrip('/')
    model = model or os.environ.get('SKI_VLM_MODEL')
    api_key = api_key if api_key is not None else os.environ.get('SKI_VLM_API_KEY', '')
    if not base_url or not model:
        raise SystemExit('set SKI_VLM_BASE_URL and SKI_VLM_MODEL (and SKI_VLM_API_KEY if the endpoint needs one)')
    content = [{'type': 'text', 'text': prompt}]
    for p in images:
        mime = mimetypes.guess_type(p)[0] or 'image/png'
        b64 = base64.b64encode(open(p, 'rb').read()).decode()
        content.append({'type': 'image_url', 'image_url': {'url': 'data:%s;base64,%s' % (mime, b64)}})
    body = json.dumps({'model': model, 'max_tokens': max_tokens,
                       'messages': [{'role': 'user', 'content': content}]}).encode()
    headers = {'Content-Type': 'application/json'}
    if api_key:
        headers['Authorization'] = 'Bearer ' + api_key
    req = urllib.request.Request(base_url + '/chat/completions', data=body, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        j = json.loads(r.read())
    return j['choices'][0]['message']['content']


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--image', action='append', default=[], help='image path (repeatable)')
    ap.add_argument('--prompt')
    ap.add_argument('--prompt-file')
    ap.add_argument('--context', default='', help='appended to the prompt (what the user said, route keys, ...)')
    ap.add_argument('--model'); ap.add_argument('--base-url')
    a = ap.parse_args()
    prompt = open(a.prompt_file, encoding='utf-8').read() if a.prompt_file else (a.prompt or '')
    if a.context:
        prompt += '\n\nContext:\n' + a.context
    if not prompt:
        sys.exit('give --prompt or --prompt-file')
    print(ask(prompt, a.image, model=a.model, base_url=a.base_url))


if __name__ == '__main__':
    main()
