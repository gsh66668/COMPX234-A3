import socket
import sys

def send(sock, op, k, v=None):
    if op=="READ": msg = f"R {k}"
    elif op=="GET": msg = f"G {k}"
    elif op=="PUT": msg = f"P {k} {v}"
    else: return "ERR unknown op"
    total = len(msg)+3
    if total<7 or total>999: return "ERR size invalid"
    full = f"{total:03d}{msg}"
    sock.sendall(full.encode())
    r_len = sock.recv(3).decode()
    if not r_len: return "ERR no reply"
    r_body = sock.recv(int(r_len)).decode()
    return r_body

def main():
    if len(sys.argv)!=4:
        print("Usage: python client.py <host> <port> <req_file>")
        return
    host, port, file = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    sock = socket.socket()
    try:
        sock.connect((host, port))
    except:
        print("Connect failed")
        return
    try:
        with open(file, encoding="utf-8") as f:
            lines = f.readlines()
    except:
        print("File error")
        sock.close()
        return
    for line in lines:
        line = line.strip()
        if not line: continue
        parts = line.split(maxsplit=2)
        op = parts[0].upper()
        if op not in ["PUT","READ","GET"]:
            print(f"{line}: ERR unknown op")
            continue
        if op == "PUT":
            if len(parts)<3:
                print(f"{line}: ERR invalid PUT")
                continue
            k, v = parts[1], parts[2]
            if len(f"{k} {v}")>970:
                print(f"{line}: ERR too long")
                continue
            res = send(sock, op, k, v)
        else:
            if len(parts)<2:
                print(f"{line}: ERR invalid {op}")
                continue
            k = parts[1]
            res = send(sock, op, k)
        print(f"{line}: {res}")
    sock.close()

if __name__ == "__main__":
    main()
