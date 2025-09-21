import time
from summarizer import summarize_file

def test_latency(runs=5):
    """Measure P50 and P95 latency of the summarization pipeline."""
    times = []
    for _ in range(runs):
        start = time.time()
        summarize_file("data/consult_1.json")
        times.append(time.time() - start)
    times.sort()
    p50 = times[int(len(times) * 0.5)]
    p95 = times[int(len(times) * 0.95)]
    print(f"Latency over {runs} runs: P50 = {p50:.2f}s, P95 = {p95:.2f}s")
