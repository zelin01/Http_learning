import socket
import os
import mimetypes
import datetime

STATIC_DIR = os.path.abspath("./public")

# ---------- 构造响应 ----------
def make_response_bytes(body: bytes, status="200 OK",
                        content_type="application/octet-stream") -> bytes:
    headers = (
        f"HTTP/1.1 {status}\r\n"
        f"Content-Type: {content_type}\r\n"
        f"Content-Length: {len(body)}\r\n"
        f"Connection: close\r\n"
        f"\r\n"
    ).encode("utf-8")
    return headers + body

def make_response(body: str, status="200 OK",
                  content_type="text/html; charset=utf-8") -> bytes:
    return make_response_bytes(body.encode("utf-8"), status, content_type)

# ---------- 解析请求 ----------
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
            k, v = line.split(":", 1)
            headers[k.strip().lower()] = v.strip()
    return {"method": method, "path": path, "version": version, "headers": headers}

# ---------- 静态文件 ----------
def serve_static(path: str) -> bytes:
    if path == "/":
        path = "/index.html"
    file_path = os.path.abspath(os.path.join(STATIC_DIR, path.lstrip("/")))
    if not file_path.startswith(STATIC_DIR + os.sep):
        return make_response("<h1>403 Forbidden</h1>", status="403 Forbidden")
    if not os.path.isfile(file_path):
        return make_response(f"<h1>404 {path} 不存在</h1>", status="404 Not Found")
    ctype = mimetypes.guess_type(file_path)[0] or "application/octet-stream"
    if ctype.startswith("text/"):
        ctype += "; charset=utf-8"
    with open(file_path, "rb") as f:
        return make_response_bytes(f.read(), content_type=ctype)

# ---------- 路由 ----------
def route_time(req):
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    return make_response(now, content_type="text/plain; charset=utf-8")

ROUTES = {
    "/api/time": route_time,
}

def handle_request(req: dict) -> bytes:
    handler = ROUTES.get(req["path"])
    if handler:
        return handler(req)
    return serve_static(req["path"])

# ---------- 主循环 ----------
def main():
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("0.0.0.0", 8000))
    srv.listen(5)
    print("🚀 listening on http://localhost:8000")
    while True:
        cli, addr = srv.accept()
        try:
            data = cli.recv(4096)
            raw = data.decode("utf-8", errors="replace")
            req = parse_request(raw)
            if not req:
                cli.sendall(make_response("<h1>400 Bad Request</h1>", status="400 Bad Request"))
                continue
            print(f"[{datetime.datetime.now():%H:%M:%S}] {req['method']} {req['path']}")
            resp = handle_request(req)
            cli.sendall(resp)
        except Exception as e:
            print("❌ error:", e)
        finally:
            cli.close()

if __name__ == "__main__":
    main()