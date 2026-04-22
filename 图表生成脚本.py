import http.server
import socket
import threading
import time
import webbrowser
import sys
from pathlib import Path


APP_NAME = "ECharts 图表导出图片工具"
APP_VERSION = "V1.0"


def find_free_port(start=4173, end=4299):
    for port in range(start, end + 1):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            if sock.connect_ex(("127.0.0.1", port)) != 0:
                return port
    raise RuntimeError("未找到可用端口。")


def start_static_server(root_dir, port):
    handler = http.server.SimpleHTTPRequestHandler
    server = http.server.ThreadingHTTPServer(
        ("127.0.0.1", port),
        lambda *args, **kwargs: handler(*args, directory=str(root_dir), **kwargs),
    )
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server


def main():
    if getattr(sys, "frozen", False):
        app_dir = Path(sys.executable).resolve().parent
    else:
        app_dir = Path(__file__).resolve().parent
    dist_dir = app_dir / "dist"

    if not dist_dir.exists():
        raise FileNotFoundError(
            "未找到前端构建产物 dist。\n"
            "请先在当前目录执行：\n"
            "npm install\n"
            "npm run build"
        )

    port = find_free_port()
    server = start_static_server(dist_dir, port)
    url = f"http://127.0.0.1:{port}"

    print(f"正在启动 {APP_NAME} {APP_VERSION} ...")
    print(f"本地地址：{url}")
    print("当前版本为 Vue 离线工作台，导出图片使用图表实例级输出。")

    webbrowser.open(url)

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n正在关闭本地服务...")
    finally:
        server.shutdown()
        server.server_close()


if __name__ == "__main__":
    main()
