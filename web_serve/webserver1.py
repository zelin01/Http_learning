# 实现一个极其简单的web服务器
import socket

# HOST 绑定的网卡 ‘’ 表示所有网卡， PORT 端口
HOST, PORT = '', 8080

# 创建并配置监听 socker
# AF_INET: 使用ipv4
# SOCK_STREAM: 使用TCP

listen_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
# SO_REUSEADDR: 允许服务器重启后立刻重新绑定同一端口，不用等操作系统释放
listen_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
# 绑定网卡和端口
listen_socket.bind((HOST, PORT))
# 开始监听，1是等待队列长度（backlog），表示最多允许 1 个尚未被 accept 的连接排队
listen_socket.listen(1)
print(f'Serving HTTP on port {PORT} ...')

while True:
    # 阻塞，没有新连接时程序停在这里等待
    # client_connection：一个新的 socket，专门用于和这个客户端通信
    # client_address：客户端的地址
    client_connection, client_address = listen_socket.accept()
    # recv(1024)：从客户端读取最多 1024 字节的数据。HTTP 请求就是通过 TCP 发过来的字节流。
    request_data = client_connection.recv(1024)
    print(request_data.decode('utf-8'))

    # 服务端响应
    http_response = b"""\
HTTP/1.1 200 OK

Hello, World!
"""
    client_connection.sendall(http_response)
    client_connection.close()