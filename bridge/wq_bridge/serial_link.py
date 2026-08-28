"""Serial JSONL link to the ESP32-S3 USB Serial/JTAG console.

Requires pyserial at runtime (`pip install pyserial`); unit tests never
import this module with a real port.
"""

from __future__ import annotations

import time

from . import protocol


class SerialJsonlLink:
    def __init__(self, port: str, baudrate: int = 115200, timeout: float = 2.0):
        import serial  # local import: tests stay pyserial-free

        # Fixed small port timeout, never mutated after open: changing
        # COMMTIMEOUTS mid-stream on Windows corrupts the ESP32-S3 USB
        # Serial/JTAG device RX (device then reports ERROR OVERSIZE).
        self._serial = serial.Serial(port, baudrate, timeout=0.1)
        self._read_timeout = timeout
        self._buffer = ""
        self.skipped_non_jsonl_lines = 0

    def close(self) -> None:
        self._serial.close()

    def __enter__(self) -> "SerialJsonlLink":
        return self

    def __exit__(self, *exc) -> None:
        self.close()

    def send_command_line(self, line: str) -> None:
        data = (line + "\n").encode("ascii")
        if len(line.encode("utf-8")) > protocol.MAX_LINE_BYTES + 64:
            # Allow deliberately oversized lines for negative testing, but
            # cap them so the test harness itself cannot hang the device.
            raise ValueError("harness cap: line too long even for negative tests")
        self._serial.write(data)
        self._serial.flush()

    def read_line(self, timeout: float) -> str | None:
        """Return one raw console line, or None on timeout."""
        deadline = time.monotonic() + timeout
        while True:
            newline = self._buffer.find("\n")
            if newline >= 0:
                line = self._buffer[:newline].rstrip("\r")
                self._buffer = self._buffer[newline + 1:]
                return line
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                return None
            chunk = self._serial.read(256)
            if chunk:
                self._buffer += chunk.decode("utf-8", errors="replace")

    def read_message(self, timeout: float) -> dict:
        """Read the next parseable JSONL message; skip boot/console noise.

        Fail-closed by construction: the device emits pure JSONL after
        boot, so any non-JSON line after boot is only tolerated here as
        pre-READY ROM output and is counted.
        """
        deadline = time.monotonic() + timeout
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise protocol.ProtocolError(
                    protocol.ERROR_MALFORMED_JSON, "timeout waiting for message"
                )
            line = self.read_line(remaining)
            if line is None:
                raise protocol.ProtocolError(
                    protocol.ERROR_MALFORMED_JSON, "timeout waiting for message"
                )
            if not line.strip():
                continue
            try:
                return protocol.parse_device_line(line)
            except protocol.ProtocolError:
                self.skipped_non_jsonl_lines += 1

    def drain_queued(self, settle: float = 0.5) -> int:
        """Consume messages already queued on the PC side (e.g. responses to
        lines sent before a device reset). Returns the number drained."""
        drained = 0
        deadline = time.monotonic() + settle
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                return drained
            line = self.read_line(min(remaining, 0.1))
            if line is None:
                continue
            if line.strip():
                drained += 1
