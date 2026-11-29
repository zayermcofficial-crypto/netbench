import multiprocessing
import socket
import time
import argparse
import os
import signal
from dataclasses import dataclass, field

@dataclass
class Config:
    host: str = "127.0.0.1"
    port: int = 9999
    packet_size: int = 1400
    duration: int = 30
    workers: int = multiprocessing.cpu_count()
    payload: bytes = field(default_factory=lambda: os.urandom(1400))

def worker(config: Config, counter: multiprocessing.Value, stop: multiprocessing.Event):
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 65536)
    target = (config.host, config.port)
    payload = config.payload[:config.packet_size]
    local = 0
    while not stop.is_set():
        try:
            sock.sendto(payload, target)
            local += 1
            if local % 10000 == 0:
                with counter.get_lock():
                    counter.value += local
                local = 0
        except OSError:
            pass
    with counter.get_lock():
        counter.value += local
    sock.close()

def monitor(counter: multiprocessing.Value, stop: multiprocessing.Event, duration: int, psize: int):
    start = time.time()
    prev, prev_t = 0, start
    while not stop.is_set():
        time.sleep(1)
        now = time.time()
        cur = counter.value
        elapsed = now - start
        pps = (cur - prev) / (now - prev_t)
        mbps = (pps * psize * 8) / 1_000_000
        print(
            f"\r[{elapsed:5.1f}s] pkts: {cur:>12,} | pps: {pps:>10,.0f} | {mbps:>8.2f} mbps",
            end='', flush=True
        )
        prev, prev_t = cur, now
        if elapsed >= duration:
            stop.set()
    print()

def run(config: Config):
    print(f"[*] {config.host}:{config.port} | {config.workers} workers | {config.packet_size}B | {config.duration}s")
    counter = multiprocessing.Value('L', 0)
    stop = multiprocessing.Event()
    procs = []

    for _ in range(config.workers):
        p = multiprocessing.Process(target=worker, args=(config, counter, stop), daemon=True)
        p.start()
        procs.append(p)

    mon = multiprocessing.Process(target=monitor, args=(counter, stop, config.duration, config.packet_size), daemon=True)
    mon.start()

    signal.signal(signal.SIGINT, lambda s, f: stop.set())

    for p in procs:
        p.join()
    mon.join()

    total = counter.value
    mb = (total * config.packet_size) / 1_000_000
    print(f"[+] total: {total:,} pkts | {mb:.2f} MB | avg {total/config.duration:,.0f} pps | {(mb*8)/config.duration:.2f} mbps avg")

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=9999)
    p.add_argument("--size", type=int, default=1400)
    p.add_argument("--duration", type=int, default=30)
    p.add_argument("--workers", type=int, default=multiprocessing.cpu_count())
    args = p.parse_args()

    run(Config(
        host=args.host,
        port=args.port,
        packet_size=min(args.size, 65507),
        duration=args.duration,
        workers=args.workers,
        payload=os.urandom(min(args.size, 65507))
    ))
