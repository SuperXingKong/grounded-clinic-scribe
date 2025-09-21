import json
import time

class Timer:
    def __enter__(self):
        self.start = time.time()
        return self
    def __exit__(self, exc_type, exc_value, traceback):
        self.elapsed = time.time() - self.start

def load_json(path: str):
    with open(path, 'r') as f:
        return json.load(f)
