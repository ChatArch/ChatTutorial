"""Copy one file to a server over several connections (a jump host may give each connection only 20-30 KB/s, and may drop the
line when more than about six start together).

  python3 send.py FILE HOST REMOTE_PATH [connections]"""
import hashlib, pathlib, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
src, host, dst = pathlib.Path(sys.argv[1]), sys.argv[2], sys.argv[3]
n = int(sys.argv[4]) if len(sys.argv) > 4 else 6
data = src.read_bytes(); step = -(-len(data) // n)
parts = [data[i * step:(i + 1) * step] for i in range(n)]


def put(i):
    for attempt in range(4):
        time.sleep(0.4 * i if attempt == 0 else 3)
        r = subprocess.run(["ssh", "-o", "ConnectTimeout=25", host, f"cat > '{dst}.part{i:02d}' && wc -c < '{dst}.part{i:02d}'"], input=parts[i], capture_output=True)
        if r.returncode == 0 and r.stdout.split() and int(r.stdout.split()[-1]) == len(parts[i]): return True
    return False


t = time.time()
with ThreadPoolExecutor(n) as ex: ok = list(ex.map(put, range(n)))
if not all(ok): sys.exit(f"failed parts: {[i for i, o in enumerate(ok) if not o]}")
r = subprocess.run(["ssh", host, f"cat '{dst}'.part?? > '{dst}' && rm -f '{dst}'.part?? && sha256sum '{dst}'"], capture_output=True, text=True)
same = r.stdout.split()[:1] == [hashlib.sha256(data).hexdigest()]
print(f"{len(data) / 1e6:.1f} MB in {time.time() - t:.0f} s, checksum {'ok' if same else 'DIFFERS'}")
sys.exit(0 if same else 1)
