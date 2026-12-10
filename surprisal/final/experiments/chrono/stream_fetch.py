"""Stream a ChronoGPT fp32 checkpoint from Hugging Face and write a bf16 safetensors copy (3.1 GB instead
of 7.4 GB on disk). The model runs in bf16 anyway (the reference forward casts all weights to bf16), so
nothing is lost.

How: the checkpoint is a torch zip archive with STORED (uncompressed) members. We read it through HTTP
range requests (zipfile over a seekable HTTP file object), unpickle data.pkl with a restricted unpickler
that only records tensor metadata (no code execution beyond an allow-list), write the safetensors header
from that metadata, then stream each storage, convert fp32 -> bf16, and append it.

usage: python stream_fetch.py YEAR [OUT]       (OUT defaults to weights/chrono-gpt-v1-YEAR.safetensors)
       python stream_fetch.py --selftest
"""
import collections, io, json, os, pickle, ssl, struct, subprocess, sys, urllib.request, zipfile
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
URL = "https://huggingface.co/manelalab/chrono-gpt-v1-{y}1231/resolve/main/pytorch_model.bin"

try:
    import certifi
    CTX = ssl.create_default_context(cafile=certifi.where())
except ImportError:
    CTX = ssl.create_default_context()


class HTTPFile(io.RawIOBase):
    """Read-only seekable file over HTTP range requests, with a small read-ahead cache for zip headers."""
    def __init__(self, url, block=1 << 20):
        self.url, self.pos, self.block, self.cache = url, 0, block, (0, b"")
        r = self._get(0, 0)
        self.size = int(r.headers["Content-Range"].split("/")[-1])

    def _get(self, a, b, tries=5):
        for i in range(tries):
            try:
                return urllib.request.urlopen(urllib.request.Request(self.url, headers={"Range": f"bytes={a}-{b}"}),
                                              context=CTX, timeout=120)
            except Exception:
                if i == tries - 1:
                    raise

    def _fetch(self, a, n):
        out = bytearray()
        while len(out) < n:  # resume on short reads / dropped connections
            r = self._get(a + len(out), a + n - 1)
            while True:
                chunk = r.read(1 << 22)
                if not chunk:
                    break
                out += chunk
        return bytes(out)

    def readable(self): return True
    def seekable(self): return True
    def tell(self): return self.pos

    def seek(self, off, whence=0):
        self.pos = off if whence == 0 else (self.pos + off if whence == 1 else self.size + off)
        return self.pos

    def read(self, n=-1):
        if n is None or n < 0:
            n = self.size - self.pos
        n = max(0, min(n, self.size - self.pos))
        c0, cb = self.cache
        if c0 <= self.pos and self.pos + n <= c0 + len(cb):
            data = cb[self.pos - c0: self.pos - c0 + n]
        elif n <= self.block:
            m = min(self.block, self.size - self.pos)
            cb = self._fetch(self.pos, m)
            self.cache = (self.pos, cb)
            data = cb[:n]
        else:
            data = self._fetch(self.pos, n)
        self.pos += len(data)
        return data


class LocalFile(io.FileIO):
    pass


DTYPES = {"FloatStorage": np.float32, "HalfStorage": np.float16, "BFloat16Storage": "bf16",
          "LongStorage": np.int64, "IntStorage": np.int32}


class _Storage:
    def __init__(self, name): self.name = name


def _rebuild(storage, offset, size, stride, *rest):
    return ("tensor", storage, offset, tuple(size), tuple(stride))


class MetaUnpickler(pickle.Unpickler):
    """Allow-listed unpickler: records (dtype, key, numel) for storages and (offset, size, stride) for tensors."""
    def find_class(self, mod, name):
        if (mod, name) == ("collections", "OrderedDict"):
            return collections.OrderedDict
        if (mod, name) in [("torch._utils", "_rebuild_tensor_v2"), ("torch._utils", "_rebuild_tensor")]:
            return _rebuild
        if mod == "torch" and name in DTYPES:
            return _Storage(name)
        raise pickle.UnpicklingError(f"blocked global {mod}.{name}")

    def persistent_load(self, pid):
        kind, stype, key, loc, numel = pid
        assert kind == "storage"
        return (stype.name, key, numel)


def convert(fobj, out):
    zf = zipfile.ZipFile(fobj)
    names = zf.namelist()
    pkl = [n for n in names if n.endswith("data.pkl")][0]
    root = pkl[: -len("data.pkl")]
    sd = MetaUnpickler(io.BytesIO(zf.read(pkl))).load()
    items = []
    for k, v in sd.items():
        _, (sname, key, numel), off, size, stride = v
        assert DTYPES[sname] is np.float32, (k, sname)
        exp, acc = [], 1
        for s in reversed(size):
            exp.append(acc); acc *= s
        assert tuple(reversed(exp)) == stride or int(np.prod(size)) <= 1, f"non-contiguous {k}"
        items.append((k, key, off, size))
    items.sort(key=lambda x: (int(x[1]) if str(x[1]).isdigit() else x[1], x[2]))
    header, pos = {}, 0
    for k, key, off, size in items:
        nb = 2 * int(np.prod(size))
        header[k] = {"dtype": "BF16", "shape": list(size), "data_offsets": [pos, pos + nb]}
        pos += nb
    hb = json.dumps(header, separators=(",", ":")).encode()
    hb += b" " * (-len(hb) % 8)
    import torch
    with open(out + ".part", "wb") as f:
        f.write(struct.pack("<Q", len(hb)))
        f.write(hb)
        cur_key, arr = None, None
        for k, key, off, size in items:
            if key != cur_key:
                arr = np.frombuffer(zf.read(f"{root}data/{key}"), dtype=np.float32)
                cur_key = key
            n = int(np.prod(size))
            t = torch.from_numpy(arr[off: off + n].copy()).to(torch.bfloat16)
            f.write(t.view(torch.int16).numpy().tobytes())
    os.replace(out + ".part", out)
    return len(items)


def selftest():
    import tempfile, torch
    from safetensors.torch import load_file
    sd = collections.OrderedDict(a=torch.randn(3, 5), b=torch.randn(7), c=torch.randn(2, 2, 2))
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "x.bin")
        torch.save(sd, p)
        n = convert(open(p, "rb"), os.path.join(d, "x.safetensors"))
        got = load_file(os.path.join(d, "x.safetensors"))
        for k in sd:
            assert torch.equal(got[k], sd[k].to(torch.bfloat16)), k
    print("selftest ok", n)


if __name__ == "__main__":
    if sys.argv[1] == "--selftest":
        selftest()
        sys.exit(0)
    y = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "weights", f"chrono-gpt-v1-{y}.safetensors")
    if os.path.exists(out):
        sys.exit(0)
    n = convert(HTTPFile(URL.format(y=y)), out)
    print(f"[stream_fetch] {y}: {n} tensors -> {out}", flush=True)


def stream_state_dict(year, device="mps", workers=6, log=print):
    """Zero-disk path: fetch every storage of the remote checkpoint with parallel range requests and
    return {name: bf16 tensor on `device`}. Tensors are moved to the device as they arrive."""
    import concurrent.futures as cf, time, torch
    t0 = time.time()
    hf = HTTPFile(URL.format(y=year))
    zf = zipfile.ZipFile(hf)
    pkl = [n for n in zf.namelist() if n.endswith("data.pkl")][0]
    root = pkl[: -len("data.pkl")]
    sd = MetaUnpickler(io.BytesIO(zf.read(pkl))).load()
    by_key = collections.defaultdict(list)
    for k, v in sd.items():
        _, (sname, key, numel), off, size, stride = v
        assert DTYPES[sname] is np.float32, (k, sname)
        by_key[key].append((k, off, size))
    def curl_range(a, n, tries=5):
        for _ in range(tries):
            r = subprocess.run(["curl", "-sL", "--retry", "5", "-r", f"{a}-{a + n - 1}", hf.url], capture_output=True)
            if r.returncode == 0 and len(r.stdout) == n:
                return r.stdout
        raise IOError(f"range {a}+{n} failed")

    def span(key):   # data offset = local header offset + 30 + name len + local extra len
        zi = zf.getinfo(f"{root}data/{key}")
        assert zi.compress_type == zipfile.ZIP_STORED
        n_name, n_extra = struct.unpack("<HH", curl_range(zi.header_offset, 30)[26:30])
        return key, (zi.header_offset + 30 + n_name + n_extra, zi.file_size)

    with cf.ThreadPoolExecutor(16) as ex:
        spans = dict(ex.map(span, list(by_key)))

    def get(key):
        a, n = spans[key]
        return key, curl_range(a, n)

    out, nbytes = {}, 0
    with cf.ThreadPoolExecutor(workers) as ex:
        for key, raw in ex.map(get, sorted(spans, key=lambda k: -spans[k][1])):
            arr = np.frombuffer(raw, dtype=np.float32)
            nbytes += len(raw)
            for k, off, size in by_key[key]:
                n = int(np.prod(size))
                out[k] = torch.from_numpy(arr[off: off + n].copy()).view(*size).to(device=device, dtype=torch.bfloat16)
            del raw, arr
    log(f"[stream] {year}: {len(out)} tensors, {nbytes / 2**30:.2f} GiB in {time.time() - t0:.0f}s")
    return out


def _fetch_url(self, url, a, n):
    self.url = url
    return HTTPFile._fetch(self, a, n)


HTTPFile._fetch_url = _fetch_url
