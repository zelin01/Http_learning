import socket
import traceback
from urllib.parse import urlparse, parse_qs

class Request:
    def __init__(self, raw: str):
        head, _, body = raw.partition("\r\n\r\n")
        lines = head.split("\r\n")
        method, target, _ = lines[0].split(" ")
        parsed = urlparse(target)

        self.method = method
        self.path = parsed.path
        self.query = parse_qs(parsed.query)
        self.body = body
        self.headers = {}

        for line in lines[1:]:
            if ':' in line:
                k, v = line.split(":", 1)
                self.headers[k.strip().lower()] = v.split()

class Response:
    def __init__(self):
        self.routes = {}

    def route(self, path, method = 'GET'):

        def decorator(func):
            self.routes[(path, method)] = func
            return func
        return decorator



if __name__ == "__main__":
    raw = (
        "GET /hello?name=python&age=18 HTTP/1.1\r\n"
        "Host: 127.0.0.1:8000\r\n"
        "User-Agent: curl/7.68.0\r\n"
        "Accept: */*\r\n"
        "\r\n"
    )
    req = Request(raw)
    print("method:", req.method)
    print("path:", req.path)
    print("query:", req.query)
    print("headers:", req.headers)
    print("body:", repr(req.body))