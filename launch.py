"""
VocaMaster Launcher
- Applies Windows socket fix before asyncio starts
- Binds to 0.0.0.0 so tablet on same WiFi can connect via Network URL
"""
import sys
import socket

if sys.platform == "win32":
    # Fix WinError 10014: socket.listen()
    _orig_listen = socket.socket.listen
    def _patched_listen(self, backlog=None):
        try:
            return _orig_listen(self) if backlog is None else _orig_listen(self, backlog)
        except OSError as e:
            if getattr(e, 'winerror', None) == 10014:
                try:
                    return _orig_listen(self, 0)
                except OSError:
                    return _orig_listen(self)
            raise
    socket.socket.listen = _patched_listen

    # Fix WinError 10014: socket.bind()
    _orig_bind = socket.socket.bind
    def _patched_bind(self, address):
        if isinstance(address, tuple) and address[0] in ("", None):
            address = ("127.0.0.1", address[1])
        try:
            return _orig_bind(self, address)
        except OSError as e:
            if getattr(e, 'winerror', None) == 10014 and isinstance(address, tuple):
                return _orig_bind(self, ("127.0.0.1", address[1]))
            raise
    socket.socket.bind = _patched_bind

    import asyncio
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

from streamlit.web import cli as stcli
# 0.0.0.0 = 같은 WiFi의 태블릿에서도 Network URL로 접속 가능
sys.argv = ["streamlit", "run", "app.py", "--server.address", "0.0.0.0", "--server.port", "8501"]
sys.exit(stcli.main())
