"""For each public name a package exports, find the first release that exports it.

Static only: release archives are downloaded as bytes and parsed with `ast`; no package code
is installed, imported or executed. Usage:
  python3 -I pypi_first_release.py <cache_dir> <out_json> <dist_name>:<import_name> ...
"""
import ast, io, json, os, re, subprocess, sys, tarfile, zipfile

UA = {"User-Agent": "granular-truthfulness-research/0.1 (academic research script)"}
REL = re.compile(r"^(\d+)\.(\d+)(?:\.(\d+))?$")

def get(url):
    # curl uses the system trust store (this Python build has no CA bundle)
    return subprocess.run(["curl", "-sfL", "-m", "60", "-A", UA["User-Agent"], url], check=True, capture_output=True).stdout

def releases(dist):
    meta = json.loads(get(f"https://pypi.org/pypi/{dist}/json"))
    out = []
    for v, files in meta["releases"].items():
        m = REL.match(v)
        if not m or not files or all(f.get("yanked") for f in files):
            continue
        files = [f for f in files if not f.get("yanked")]
        wheel = [f for f in files if f["filename"].endswith(".whl")]
        sdist = [f for f in files if f["filename"].endswith((".tar.gz", ".zip"))]
        pick = (wheel or sdist or [None])[0]
        if pick:
            out.append(((int(m[1]), int(m[2]), int(m[3] or 0)), v, pick["url"], pick["filename"], pick["upload_time"][:10]))
    return sorted(out)

def sources(blob, filename):
    """Map relative path inside the archive -> text, for .py files only (never extracted to disk)."""
    files = {}
    if filename.endswith((".whl", ".zip")):
        with zipfile.ZipFile(io.BytesIO(blob)) as z:
            for n in z.namelist():
                if n.endswith(".py"):
                    files[n] = z.read(n).decode("utf-8", "replace")
    else:
        with tarfile.open(fileobj=io.BytesIO(blob), mode="r:gz") as t:
            for m in t.getmembers():
                if m.isfile() and m.name.endswith(".py"):
                    files[m.name.split("/", 1)[1] if "/" in m.name else m.name] = t.extractfile(m).read().decode("utf-8", "replace")
    return files

def literal_all(tree):
    names, found = [], False
    for node in tree.body:
        tgt = None
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "__all__" for t in node.targets):
            tgt = node.value
        elif isinstance(node, ast.AugAssign) and isinstance(node.target, ast.Name) and node.target.id == "__all__":
            tgt = node.value
        if tgt is not None and isinstance(tgt, (ast.List, ast.Tuple)):
            found = True
            names += [e.value for e in tgt.elts if isinstance(e, ast.Constant) and isinstance(e.value, str)]
    return names if found else None

def public_api(files, imp):
    """Names exported by `import imp` (static approximation)."""
    def find(mod):  # mod like 'tenacity' or 'tenacity.wait'
        base = mod.replace(".", "/")
        for cand in (f"{base}/__init__.py", f"{base}.py", f"src/{base}/__init__.py", f"src/{base}.py"):
            if cand in files:
                return files[cand]
        return None
    seen = set()
    def exports(mod):
        if mod in seen: return set()
        seen.add(mod)
        src = find(mod)
        if src is None: return set()
        try:
            tree = ast.parse(src)
        except SyntaxError:
            return set()
        allv = literal_all(tree)
        if allv is not None:
            return set(allv)
        names = set()
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                names.add(node.name)
            elif isinstance(node, ast.Assign):
                names |= {t.id for t in node.targets if isinstance(t, ast.Name)}
            elif isinstance(node, ast.ImportFrom) and node.level >= 1:
                sub = mod if find(mod) and (f"{mod.replace('.', '/')}/__init__.py" in files or f"src/{mod.replace('.', '/')}/__init__.py" in files) else mod.rsplit(".", 1)[0]
                target = sub + ("." + node.module if node.module else "")
                for a in node.names:
                    names |= exports(target) if a.name == "*" else {a.asname or a.name}
        return {n for n in names if not n.startswith("_")}
    return exports(imp)

def main():
    cache, out_path, specs = sys.argv[1], sys.argv[2], sys.argv[3:]
    result = {}
    for spec in specs:
        dist, imp = spec.split(":")
        rels = releases(dist)
        first, per_release, errors = {}, [], []
        for key, v, url, fn, date in rels:
            path = os.path.join(cache, dist, fn)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            if not os.path.exists(path):
                open(path, "wb").write(get(url))
            try:
                api = public_api(sources(open(path, "rb").read(), fn), imp)
            except Exception as e:
                errors.append([v, repr(e)]); api = set()
            per_release.append({"version": v, "date": date, "n_public": len(api)})
            for n in sorted(api):
                first.setdefault(n, {"first_release": v, "date": date})
        result[dist] = {"import_name": imp, "n_releases": len(rels), "errors": errors,
                        "releases": per_release, "first_release_of_name": first}
        print(f"{dist}: {len(rels)} releases, {len(first)} public names with a first release, {len(errors)} parse errors")
    json.dump(result, open(out_path, "w"), indent=1)

main()
