import os
import socket
import datetime
import mimetypes
import threading

log_lock = threading.Lock()

STATIC_DIR = os.path.abspath("./public")

server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
server_socket.bind(('0.0.0.0', 8000))

server_socket.listen(5)
print("server is listening on port 8000...")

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

def parse_request(raw: str):
    lines = raw.split("\r\n")
    if not lines or not lines[0].strip():
        return None

    parts = lines[0].split(" ")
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

def read_headers(cli):
    buf = b"" # 字节缓冲区，用来累积从 socket 读到的所有字节
    while b"\r\n\r\n" not in buf:
        chunk = cli.recv(4096)
        if not chunk:
            return None, b""
        buf += chunk # 把这次读到的追加到缓冲区
    header_part, _, rest = buf.partition(b"\r\n\r\n") # 分隔符之后的全部内容，即已经读进来的 body 片段
    return header_part, rest

def parse_headers(header_bytes: bytes) -> dict:
    headers = {}
    for line in header_bytes.decode("utf-8", errors='replace').strip().split("\r\n")[1:]: # 跳过请求行，只处理 header 行
        if ":" in line:
            k, v = line.split(":", 1)
            headers[k.strip().lower()] = v.strip()
    return headers

def read_request(cli):
    headers_bytes, rest = read_headers(cli)
    if headers_bytes is None:
        return None, b""
    headers = parse_headers(headers_bytes)
    content_length = int(headers.get("content-length") or 0)
    body = rest
    while len(body) < content_length:
        chunk = cli.recv(4096)
        if not chunk:
            break
        body += chunk
    return headers_bytes, body[:content_length]

def handle_request(req: dict) -> bytes:
    path = req["path"]
    if path == "/api/time":
        now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        return make_response(now, content_type="text/plain; charset=utf-8")
    if path == "/api/echo" and req["method"] == "POST":
        return make_response_bytes(req["body"], content_type="text/plain; charset=utf-8")
    return serve_static(path)
def handle_conn(cli, addr):
    try:
        header_bytes, body_bytes = read_request(cli)
        if header_bytes is None:
            return
        req = parse_request(header_bytes.decode("utf-8", errors='replace'))
        if req is None:
            return
        req["body"] = body_bytes
        with log_lock:
            # 打印日志
            print(f"{addr} {req['method']} {req['path']} body={len(body_bytes)}")
        #time.sleep(2)
        response = handle_request(req)
        cli.sendall(response)
    except Exception as e:
        with log_lock:
            print(f"Error handling request from {addr}: {e}")
    finally:
        cli.close()

def main():
    while True:
        client_socket, client_addr = server_socket.accept()
        #handle_conn(client_socket, client_addr)
        t = threading.Thread(target=handle_conn, args=(client_socket, client_addr), daemon=True)
        t.start()

if __name__ == "__main__":
    main()





