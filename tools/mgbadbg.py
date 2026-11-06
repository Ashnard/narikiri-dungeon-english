"""mgbadbg.py: drive the Game Boy core inside mGBA from Python.

mGBA 0.10's Lua scripting can single-step (`emu:step()`), read registers and memory domains, take screenshots and open
TCP sockets - everything PyBoy could not do. The Lua side (`tools/hooks/vwfdbg.lua`) connects OUT to this process, so
the emulator never blocks waiting for a connection.

Typical use:

    with Debugger() as dbg:
        dbg.cmd("frame 120")
        print(dbg.pc())
        print(dbg.read(0x9800, 16))

The listener must be up before the script is Run in mGBA's Scripting window.
"""
import socket
import time

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 45454


class Debugger:
    def __init__(self, host=DEFAULT_HOST, port=DEFAULT_PORT, listen_timeout=120):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.bind((host, port))
        self.sock.listen(1)
        self.sock.settimeout(listen_timeout)
        self.conn = None
        self.buf = b""

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    def wait_for_script(self, timeout=120):
        """Block until the Lua script connects (i.e. until it has been Run in mGBA)."""
        self.sock.settimeout(timeout)
        self.conn, addr = self.sock.accept()
        self.conn.settimeout(30)
        return addr

    def _readline(self):
        while b"\n" not in self.buf:
            chunk = self.conn.recv(4096)
            if not chunk:
                raise ConnectionError("mGBA closed the connection")
            self.buf += chunk
        line, _, self.buf = self.buf.partition(b"\n")
        return line.decode("ascii", "replace").strip()

    def cmd(self, text):
        if self.conn is None:
            raise RuntimeError("no script connected - call wait_for_script() first")
        self.conn.sendall((text + "\n").encode("ascii"))
        return self._readline()

    # convenience wrappers -------------------------------------------------------------------------------------
    def ping(self):
        return self.cmd("ping")

    def pc(self):
        return int(self.cmd("pc").split("=")[1], 16)

    def reg(self, name):
        reply = self.cmd(f"reg {name}")
        return reply.split("=", 1)[1]

    def read(self, addr, length):
        reply = self.cmd(f"read {addr:X} {length}")
        if not reply.startswith("DATA "):
            raise RuntimeError(reply)
        data = bytes.fromhex(reply[5:])
        return data

    def readd(self, domain, addr, length):
        reply = self.cmd(f"readd {domain} {addr:X} {length}")
        if not reply.startswith("DATA "):
            raise RuntimeError(reply)
        return bytes.fromhex(reply[5:])

    def step(self, n=1):
        return self.cmd(f"step {n}")

    def frame(self, n=1):
        return self.cmd(f"frame {n}")

    def key(self, name):
        return self.cmd(f"key {name}")

    def shot(self, path):
        return self.cmd(f"shot {path}")

    def watch(self, addr, length, stepmax, domain=None):
        cmd = f"watch {addr:X} {length} {stepmax}"
        if domain:
            cmd += f" {domain}"
        return self.cmd(cmd)

    def close(self):
        try:
            if self.conn:
                self.cmd("quit")
        except Exception:                       # noqa: BLE001 - closing is best effort
            pass
        finally:
            if self.conn:
                self.conn.close()
            self.sock.close()


if __name__ == "__main__":
    import sys

    cmds = sys.argv[1:]
    with Debugger() as dbg:
        print("waiting for the Lua script to be Run in mGBA's Scripting window...", flush=True)
        addr = dbg.wait_for_script(timeout=300)
        print("connected from", addr, flush=True)
        if not cmds:
            cmds = ["ping", "pc", "step 1", "reg a", "read 9800 16"]
        for c in cmds:
            try:
                print(f"{c} -> {dbg.cmd(c)}", flush=True)
            except Exception as exc:            # noqa: BLE001 - report and continue probing
                print(f"{c} -> EXC {exc}", flush=True)
