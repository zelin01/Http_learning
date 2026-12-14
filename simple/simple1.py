import os
import socket
import datetime
import mimetypes
import threading
import time

log_lock = threading.Lock()

STATIC_DIR = os.path.abspath("./public")

server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
server_socket.bind(('0.0.0.0', 8000))

server_socket.listen(5)
print("server is listening on port 8000...")

def parse_request(raw: str):
    lines = raw.split("\r\n")
    if not lines or not lines[0].strip():
        return None

    request_line = lines[0]
    parts = request_line.split(" ")
    if len(parts) < 3:
        return None
    method, path, version = parts[0], parts[1], parts[2]

    headers = {}
    for line in lines[1:]:
        if line == "":
            break
        if ":" in line:
            key, value = line.split(":", 1)
            headers[key.strip().lower()] = value.strip()
    return {
        "method": method,
        "path": path,
        "version": version,
        "headers": headers
    }

def make_response(
        body: str,
        status: str = "200 OK",
        content_type: str = "text/html; charset=utf-8"
) -> bytes:
    body_bytes = body.encode("utf-8")
    headers = (
        f"HTTP/1.1 {status}\r\n"
        f"Content-Type: {content_type}\r\n"
        f"Content-Length: {len(body_bytes)}\r\n"
        f"Connection: close\r\n"
        f"\r\n"
    ).encode("utf-8")
    return headers + body_bytes

def make_response_bytes(body: bytes, status: str = "200 OK", content_type: str = "application/octet-stream") -> bytes:
    headers = (
        f"HTTP/1.1 {status}\r\n"
        f"Content-Type: {content_type}\r\n"
        f"Content-Length: {len(body)}\r\n"
        f"Connection: close\r\n"
        f"\r\n"
    ).encode("utf-8")
    return headers + body

def serve_static(path: str) -> bytes:
    if path == "/":
        path = "/index.html"

    file_path = os.path.abspath(os.path.join(STATIC_DIR, path.lstrip("/")))
    if not file_path.startswith(STATIC_DIR + os.sep):
        return make_response("<h1>403 Forbidden</h1><p>Access denied.</p>", status="403 Forbidden")

    if not os.path.isfile(file_path):
        return make_response("<h1>404 Not Found</h1><p>The requested file was not found on this server.</p>", status="404 Not Found")

    content_type = mimetypes.guess_type(file_path)[0] or "application/octet-stream"
    if content_type.startswith("text/"):
        content_type += "; charset=utf-8"

    with open(file_path, "rb") as f:
        body = f.read()
    return make_response_bytes(body, content_type = content_type)



def handle_request(req: dict) -> bytes:
    path = req["path"]
    if path == "/api/time":
        now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        return make_response(now, content_type="text/plain; charset=utf-8")
    return serve_static(path)

def handle_conn(cli, addr):
    try:
        data = cli.recv(4096)
        raw = data.decode("utf-8", errors='replace')
        req = parse_request(raw)
        if req is None:
            return
        with log_lock:
            print(f"{addr} {req['method']} {req['path']}")
            print(f"client {addr} connected")
        #time.sleep(2)
        response = handle_request(req)
        cli.sendall(response)
    except Exception as e:
        with log_lock:
            print(f"Error handling request from {addr}: {e}")
    finally:
        cli.close()

while True:
    client_socket, client_addr = server_socket.accept()
    #handle_conn(client_socket, client_addr)
    t = threading.Thread(target=handle_conn, args=(client_socket, client_addr), daemon=True)
    t.start()





