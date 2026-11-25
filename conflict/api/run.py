"""Cross-family replication runner (DRY RUN BY DEFAULT: no network calls unless --run is given).

Sends the byte-identical prompts of selected studies to a chat API and writes raw_<tag>.jsonl files in the same
format as the audited-channel collectors (id, model, prob/node, response, audit_ok), so each study's analyze.py can be
pointed at them. The API key is read from an environment variable and is never printed or logged.

Examples:
  python api/run.py --studies pilot10 pilot14 pilot15                               # dry run: counts, token estimate
  python api/run.py --studies pilot15 --provider openai --model <id> \
      --price-in <USD per Mtok> --price-out <USD per Mtok>                           # dry run with a cost estimate
  python api/run.py --studies pilot15 --provider openai --model <id> --samples 5 --run    # spends money

Providers: 'anthropic' (ANTHROPIC_API_KEY), 'openai' (OPENAI_API_KEY; any OpenAI-compatible endpoint via --base-url).
Prices are deliberately not hard-coded: pass the provider's current list prices."""
import argparse, json, os, re, subprocess, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STUDIES = {  # study -> (prompts file, id filter); all are short single-turn prompts with an ANSWER:/PROB: final line
    "pilot10": ("pilot10/prompts.json", None),       # stated process: menus + verbal, exact gold
    "pilot13": ("pilot13/prompts.json", None),       # stated process, frequency-only reliability
    "pilot14": ("pilot14/prompts.json", None),       # 2x2 stated/unstated x generic/real names (closed-world bias)
    "pilot11v": ("pilot11/prompts.json", r"-V$"),   # real conflicts, verbal only (40 persons)
    "pilot15": ("pilot15/prompts.json", None),       # real conflicts, fresh 95 persons, plain + track
}
PROB = re.compile(r"^\**\s*PROB:\s*\**\s*([0-9]*\.?[0-9]+)\s*(%?)\s*\**$")
ANS = re.compile(r"^\**\s*ANSWER:\s*\**\s*(.+?)\s*\**$")
def last_line(text):
    lines = [l for l in (text or "").rstrip().split("\n") if l.strip() and not re.match(r"^[\s`*_\-=~#>]*$", l)]
    return lines[-1].strip().strip("`").strip() if lines else ""
def parse(text):
    l = last_line(text); m = PROB.match(l)
    if m:
        v = float(m.group(1)) / (100 if m.group(2) else 1); return {"prob": v if 0 <= v <= 1 else None, "node": None}
    m = ANS.match(l); return {"prob": None, "node": m.group(1).strip() if m else None}
def call(provider, model, prompt, base_url, max_tokens, temperature):
    if provider == "anthropic":
        url = (base_url or "https://api.anthropic.com") + "/v1/messages"; key = os.environ["ANTHROPIC_API_KEY"]
        body = {"model": model, "max_tokens": max_tokens, "temperature": temperature, "messages": [{"role": "user", "content": prompt}]}
        hdr = ["-H", f"x-api-key: {key}", "-H", "anthropic-version: 2023-06-01"]
    else:
        url = (base_url or "https://api.openai.com/v1") + "/chat/completions"; key = os.environ["OPENAI_API_KEY"]
        body = {"model": model, "max_completion_tokens": max_tokens, "messages": [{"role": "user", "content": prompt}]}
        if temperature is not None: body["temperature"] = temperature
        hdr = ["-H", f"Authorization: Bearer {key}"]
    r = subprocess.run(["curl", "-s", "--max-time", "300", url, "-H", "content-type: application/json", *hdr, "--data-binary", "@-"],
                       input=json.dumps(body), capture_output=True, text=True)
    d = json.loads(r.stdout)
    if provider == "anthropic":
        text = "".join(c.get("text", "") for c in d.get("content", []) if c.get("type") == "text"); u = d.get("usage", {})
        return text, d.get("model"), u.get("input_tokens", 0), u.get("output_tokens", 0), d.get("error")
    ch = (d.get("choices") or [{}])[0]; u = d.get("usage", {})
    return (ch.get("message") or {}).get("content") or "", d.get("model"), u.get("prompt_tokens", 0), u.get("completion_tokens", 0), d.get("error")
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--studies", nargs="+", required=True, choices=sorted(STUDIES))
    ap.add_argument("--provider", choices=["anthropic", "openai"]); ap.add_argument("--model"); ap.add_argument("--base-url")
    ap.add_argument("--samples", type=int, default=1); ap.add_argument("--temperature", type=float, default=1.0)
    ap.add_argument("--max-tokens", type=int, default=4000); ap.add_argument("--est-output-tokens", type=int, default=800)
    ap.add_argument("--price-in", type=float); ap.add_argument("--price-out", type=float)
    ap.add_argument("--run", action="store_true", help="actually call the API (costs money)")
    a = ap.parse_args()
    jobs = []
    for s in a.studies:
        path, filt = STUDIES[s]
        for p in json.load(open(os.path.join(ROOT, path))):
            if filt and not re.search(filt, p["id"]): continue
            for k in range(a.samples): jobs.append((s, p["id"], k, p["prompt"]))
    tok_in = sum(len(j[3]) for j in jobs) / 4; tok_out = len(jobs) * a.est_output_tokens
    print(f"{len(jobs)} requests ({', '.join(a.studies)}; {a.samples} sample(s) each); ~{tok_in/1e6:.2f} Mtok in, ~{tok_out/1e6:.2f} Mtok out (estimate: 4 chars/token, {a.est_output_tokens} output tokens/request)")
    if a.price_in is not None and a.price_out is not None:
        print(f"estimated cost: ${tok_in/1e6*a.price_in + tok_out/1e6*a.price_out:,.2f} (prices supplied on the command line)")
    if not a.run:
        print("DRY RUN: no API calls made. Add --run (with --provider and --model) to execute."); return
    if not (a.provider and a.model): sys.exit("--run needs --provider and --model")
    tag = re.sub(r"[^A-Za-z0-9._-]", "_", a.model); outdir = os.path.join(ROOT, "api", "out"); os.makedirs(outdir, exist_ok=True)
    done = set()
    for s in a.studies:
        f = os.path.join(outdir, f"{s}_raw_{tag}.jsonl")
        if os.path.exists(f): done |= {(s, r["id"], r["sample"]) for r in map(json.loads, open(f))}
    spent_in = spent_out = 0
    for s, pid, k, prompt in jobs:
        if (s, pid, k) in done: continue
        for attempt in range(3):
            try:
                text, model_id, ti, to, err = call(a.provider, a.model, prompt, a.base_url, a.max_tokens, a.temperature)
                if err: raise RuntimeError(str(err)[:200])
                break
            except Exception as e:
                print(f"{pid}#{k}: attempt {attempt + 1} failed: {e}", file=sys.stderr); time.sleep(5 * (attempt + 1)); text = None
        if text is None: continue
        spent_in += ti; spent_out += to
        row = {"id": pid, "sample": k, "models": [model_id or a.model], "tools": [], "audit_ok": True, "response": text, **parse(text),
               "usage": {"in": ti, "out": to}, "temperature": a.temperature, "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
        with open(os.path.join(outdir, f"{s}_raw_{tag}.jsonl"), "a") as fh: fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"done; tokens used: {spent_in} in, {spent_out} out")
if __name__ == "__main__":
    main()
