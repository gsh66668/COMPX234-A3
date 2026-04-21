import socket
import threading
import time
from typing import Dict, Tuple

class TupleSpace:
    def __init__(self):
        self.data: Dict[str, str] = {}
        self.lock = threading.Lock()
        # 统计字段
        self.total_clients = 0
        self.total_ops = 0
        self.total_reads = 0
        self.total_gets = 0
        self.total_puts = 0
        self.total_errors = 0

    def put(self, key: str, value: str) -> Tuple[bool, str]:
        with self.lock:
            self.total_ops += 1
            self.total_puts += 1
            if key in self.data:
                self.total_errors += 1
                return False, f"ERR {key} already exists"
            self.data[key] = value
            return True, f"OK ({key}, {value}) added"

    def read(self, key: str) -> Tuple[bool, str]:
        with self.lock:
            self.total_ops += 1
            self.total_reads += 1
            if key not in self.data:
                self.total_errors += 1
                return False, f"ERR {key} does not exist"
            val = self.data[key]
            return True, f"OK ({key}, {val}) read"

    def get(self, key: str) -> Tuple[bool, str]:
        with self.lock:
            self.total_ops += 1
            self.total_gets += 1
            if key not in self.data:
                self.total_errors += 1
                return False, f"ERR {key} does not exist"
            val = self.data.pop(key)
            return True, f"OK ({key}, {val}) removed"

    def get_stats(self):
        with self.lock:
            cnt = len(self.data)
            if cnt == 0:
                avg_tup = avg_key = avg_val = 0.0
            else:
                sum_k = sum(len(k) for k in self.data)
                sum_v = sum(len(v) for v in self.data.values())
                avg_key = sum_k / cnt
                avg_val = sum_v / cnt
                avg_tup = (sum_k + sum_v) / cnt
            return {
                "tuples": cnt,
                "avg_tuple": avg_tup,
                "avg_key": avg_key,
                "avg_val": avg_val,
                "clients": self.total_clients,
                "ops": self.total_ops,
                "reads": self.total_reads,
                "gets": self.total_gets,
                "puts": self.total_puts,
                "errors": self.total_errors
            }

ts = TupleSpace()

def handle_client(client_sock):
    global ts
    try:
        ts.total_clients += 1
        while True:
            size_b = client_sock.recv(3)
            if not size_b: break
            size = size_b.decode().strip()
            if not size.isdigit(): break
            msg_len = int(size)
            body = client_sock.recv(msg_len - 3).decode()
            full = size + body
            parts = full.split(maxsplit=2)
            if len(parts) < 2:
                resp = "ERR invalid format"
            else:
                cmd = parts[1]
                if cmd == "R":
                    k = parts[2] if len(parts)>=3 else ""
                    ok, resp = ts.read(k)
                elif cmd == "G":
                    k = parts[2] if len(parts)>=3 else ""
                    ok, resp = ts.get(k)
                elif cmd == "P":
                    if len(parts) <3:
                        resp = "ERR invalid format"
                    else:
                        kv = parts[2].split(maxsplit=1)
                        if len(kv)!=2:
                            resp = "ERR invalid format"
                        else:
                            ok, resp = ts.put(kv[0], kv[1])
                else:
                    resp = "ERR unknown cmd"
            resp_full = resp
            resp_len = f"{len(resp_full):03d}"
            client_sock.sendall((resp_len + resp_full).encode())
    except:
        pass
    finally:
        client_sock.close()

def stats_printer():
    while True:
        time.sleep(10)
        s = ts.get_stats()
        print("\n[ Tuple Space Stats (10s) ]")
        print(f"Tuples: {s['tuples']}")
        print(f"Avg tuple: {s['avg_tuple']:.2f}  Avg key: {s['avg_key']:.2f}  Avg val: {s['avg_val']:.2f}")
        print(f"Clients: {s['clients']} | Ops: {s['ops']}")
        print(f"READ:{s['reads']} GET:{s['gets']} PUT:{s['puts']} | ERR:{s['errors']}")
        print("-"*60)

def main():
    import sys
    if len(sys.argv)!=2:
        print("Usage: python server.py <port> (50000-59999)")
        return
    port = int(sys.argv[1])
    if not (50000<=port<=59999):
        print("Port must be 50000~59999")
        return
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR,1)
    s.bind(("0.0.0.0", port))
    s.listen(10)
    print(f"Server running on 0.0.0.0:{port}")
    threading.Thread(target=stats_printer, daemon=True).start()
    while True:
        csock, addr = s.accept()
        threading.Thread(target=handle_client, args=(csock,)).start()

if __name__ == "__main__":
    main()
