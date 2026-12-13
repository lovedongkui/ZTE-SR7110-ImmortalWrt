#!/usr/bin/env python3
import os, sys, termios, tty, select

dev = sys.argv[1] if len(sys.argv) > 1 else "/dev/ttyUSB0"
log_path = "/tmp/sr7110_uart.log"

fd = os.open(dev, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
attrs = termios.tcgetattr(fd)
attrs[0] = 0  # iflag
attrs[1] = 0  # oflag
attrs[2] = termios.CS8 | termios.CREAD | termios.CLOCAL
attrs[3] = 0  # lflag
attrs[4] = termios.B115200
attrs[5] = termios.B115200
termios.tcsetattr(fd, termios.TCSANOW, attrs)

stdin_fd = sys.stdin.fileno()
old_stdin = termios.tcgetattr(stdin_fd)
tty.setraw(stdin_fd)
logf = open(log_path, "ab")

sys.stdout.write(f"Connected to {dev} @ 115200 (Ctrl+] to exit, logging to {log_path})\r\n")
sys.stdout.flush()

try:
    while True:
        r, _, _ = select.select([fd, stdin_fd], [], [])
        if fd in r:
            try:
                data = os.read(fd, 4096)
                if data:
                    os.write(sys.stdout.fileno(), data)
                    logf.write(data)
                    logf.flush()
            except BlockingIOError:
                pass
        if stdin_fd in r:
            ch = os.read(stdin_fd, 64)
            if b"\x1d" in ch:  # Ctrl+]
                break
            os.write(fd, ch)
finally:
    termios.tcsetattr(stdin_fd, termios.TCSADRAIN, old_stdin)
    os.close(fd)
    logf.close()
    print(f"\nSaved log to {log_path}")
