import http.server
import socket
import threading
import sys
from pathlib import Path

import webview


APP_NAME = "ECharts 图表导出图片工具"
APP_VERSION = "V2.0"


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


class WindowApi:
    def __init__(self):
        self.window = None

    def bind(self, window):
        self.window = window

    def minimize(self):
        if self.window is not None:
            self.window.minimize()

    def toggle_maximize(self):
        if self.window is None:
            return False

        if self.window.maximized:
            self.window.restore()
            return False

        self.window.maximize()
        return True

    def is_maximized(self):
        if self.window is None:
            return False
        return bool(self.window.maximized)

    def close(self):
        if self.window is not None:
            self.window.destroy()


def main():
    if getattr(sys, "frozen", False):
        app_dir = Path(sys.executable).resolve().parent
        bundle_dir = Path(getattr(sys, "_MEIPASS", app_dir))
    else:
        app_dir = Path(__file__).resolve().parent
        bundle_dir = app_dir

    dist_candidates = [
        app_dir / "dist",
        bundle_dir / "dist",
        app_dir / "_internal" / "dist",
    ]
    dist_dir = next((path for path in dist_candidates if path.exists()), None)

    if dist_dir is None:
        raise FileNotFoundError(
            "未找到前端构建产物 dist。\n"
            "请先在当前目录执行：\n"
            "npm install\n"
            "npm run build"
        )

    port = find_free_port()
    server = start_static_server(dist_dir, port)
    url = f"http://127.0.0.1:{port}"
    api = WindowApi()

    try:
        window = webview.create_window(
            f"{APP_NAME} {APP_VERSION}",
            url,
            js_api=api,
            width=1480,
            height=960,
            min_size=(1180, 760),
            text_select=True,
            frameless=True,
            easy_drag=False,
            background_color="#0D1015",
        )
        api.bind(window)
        webview.start(private_mode=False)
    finally:
        server.shutdown()
        server.server_close()


if __name__ == "__main__":
    main()
