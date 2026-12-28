"""Run signaux in its own controlling terminal and type three Ctrl-Cs."""
import errno
import os
import pty
import select
import sys
import time

pid, fd = pty.fork()
if pid == 0:
    os.execl("./signaux", "./signaux", "int")

received = bytearray()
try:
    for marker in ("pret PID=", "Interruption n°1", "Interruption n°2", "Interruption n°3"):
        deadline = time.monotonic() + 5
        while marker.encode() not in received:
            remaining = deadline - time.monotonic()
            if remaining <= 0 or not select.select([fd], [], [], remaining)[0]:
                raise TimeoutError(marker)
            try:
                block = os.read(fd, 4096)
            except OSError as exc:
                if exc.errno != errno.EIO:
                    raise
                block = b""
            if not block:
                raise RuntimeError(f"terminal ferme avant {marker}")
            received.extend(block)
            sys.stdout.buffer.write(block.replace(b"\r\n", b"\n"))
            sys.stdout.buffer.flush()
        if marker != "Interruption n°3":
            os.write(fd, b"\x03")
    _, status = os.waitpid(pid, 0)
finally:
    os.close(fd)
sys.exit(os.waitstatus_to_exitcode(status))
