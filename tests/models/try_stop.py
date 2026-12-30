"""Test 7: kill a stage while Qwen is answering. Then no model may stay in memory."""
import subprocess, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from audit.child import start
from audit.ollama_client import client, unload

WORK = ("from audit.ollama_client import client\n"
        "for part in client().chat(model='qwen3:4b-instruct', stream=True, keep_alive='5m',"
        " options={'num_ctx': 4096, 'num_predict': 3000},"
        " messages=[{'role': 'user', 'content': 'Write a very long story about a ship.'}]):\n"
        "    print('word', flush=True)\n")
names = lambda: [m.model for m in client().ps().models]
process, stop = start([sys.executable, "-c", WORK], cwd=ROOT, stdout=subprocess.PIPE, text=True)
try:
    for _ in range(20):                       # Qwen is really answering now
        assert process.stdout.readline().strip() == "word"
    stop(); process.wait()
    print("stage stopped while answering | still in memory:", names())
finally:
    stop()
    began = time.time()
    unload()
    while names() and time.time() - began < 60:
        time.sleep(0.5)
print(f"after unload: {names()} in {time.time() - began:.1f}s |", "PASS" if not names() else "FAIL")
