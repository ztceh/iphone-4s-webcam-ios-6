#!/usr/bin/env python3
"""4S Webcam GUI receiver for Linux Mint (Tkinter + FFmpeg + V4L2)."""

import queue
import socket
import struct
import subprocess
import threading
import time
import tkinter as tk
from tkinter import ttk, messagebox

PORT = 4747
MAX_FRAME = 8 * 1024 * 1024


def read_exact(sock, count):
    chunks = []
    while count:
        data = sock.recv(count)
        if not data:
            raise ConnectionError("iPhone memutus koneksi")
        chunks.append(data)
        count -= len(data)
    return b"".join(chunks)


class WebcamGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("4S Webcam")
        self.root.geometry("520x590")
        self.root.minsize(480, 540)

        self.events = queue.Queue()
        self.worker = None
        self.stop_event = threading.Event()
        self.ffmpeg = None
        self.iproxy = None
        self.active_socket = None
        self.started = False

        self.mode = tk.StringVar(value="USB")
        self.host = tk.StringVar(value="192.168.1.5")
        self.port = tk.StringVar(value=str(PORT))
        self.device = tk.StringVar(value="/dev/video10")
        self.resolution = tk.StringVar(value="1280 × 720 (720p)")
        self.output_fps = tk.StringVar(value="Follow source")
        self.mirror = tk.BooleanVar(value=False)
        self.flip = tk.BooleanVar(value=False)
        self.status = tk.StringVar(value="Siap — hubungkan iPhone melalui USB atau Wi-Fi")
        self.connection_text = tk.StringVar(value="Disconnected")

        self._build_ui()
        self.root.after(150, self._poll_events)
        self.root.protocol("WM_DELETE_WINDOW", self.close)

    def _build_ui(self):
        pad = {"padx": 16, "pady": 6}

        header = ttk.Frame(self.root)
        header.pack(fill="x", **pad)
        ttk.Label(header, text="4S Webcam", font=("Sans", 20, "bold")).pack(anchor="w")
        ttk.Label(header, text="iPhone 4S → Linux virtual camera", foreground="#777").pack(anchor="w")

        conn = ttk.LabelFrame(self.root, text="Koneksi")
        conn.pack(fill="x", **pad)
        row = ttk.Frame(conn)
        row.pack(fill="x", padx=10, pady=8)
        ttk.Label(row, text="Mode").pack(side="left")
        modebox = ttk.Combobox(row, textvariable=self.mode, values=["USB", "Wi-Fi", "Auto"], state="readonly", width=12)
        modebox.pack(side="left", padx=8)
        modebox.bind("<<ComboboxSelected>>", self._mode_changed)
        ttk.Label(row, text="IP iPhone").pack(side="left", padx=(10, 4))
        self.host_entry = ttk.Entry(row, textvariable=self.host, width=16)
        self.host_entry.pack(side="left")
        row2 = ttk.Frame(conn)
        row2.pack(fill="x", padx=10, pady=(0, 8))
        ttk.Label(row2, text="TCP port").pack(side="left")
        ttk.Entry(row2, textvariable=self.port, width=8).pack(side="left", padx=8)
        ttk.Label(row2, text="USB mode otomatis menjalankan iproxy 4747 → 4747", foreground="#777").pack(side="left")

        video = ttk.LabelFrame(self.root, text="Output virtual camera")
        video.pack(fill="x", **pad)
        r = ttk.Frame(video)
        r.pack(fill="x", padx=10, pady=8)
        ttk.Label(r, text="Resolusi").pack(side="left")
        ttk.Combobox(
            r, textvariable=self.resolution,
            values=["640 × 480 (480p)", "1280 × 720 (720p)", "1920 × 1080 (1080p)"],
            state="readonly", width=23
        ).pack(side="left", padx=8)
        r2 = ttk.Frame(video)
        r2.pack(fill="x", padx=10, pady=(0, 8))
        ttk.Label(r2, text="FPS output").pack(side="left")
        ttk.Combobox(
            r2, textvariable=self.output_fps,
            values=["Follow source", "15", "24", "30"],
            state="readonly", width=15
        ).pack(side="left", padx=8)
        ttk.Label(r2, text="Follow source disarankan", foreground="#777").pack(side="left")

        dev = ttk.Frame(video)
        dev.pack(fill="x", padx=10, pady=(0, 8))
        ttk.Label(dev, text="Device").pack(side="left")
        ttk.Entry(dev, textvariable=self.device, width=18).pack(side="left", padx=8)
        ttk.Label(dev, text="contoh: /dev/video10", foreground="#777").pack(side="left")

        effects = ttk.LabelFrame(self.root, text="Transformasi gambar")
        effects.pack(fill="x", **pad)
        ef = ttk.Frame(effects)
        ef.pack(fill="x", padx=10, pady=10)
        ttk.Checkbutton(ef, text="Mirror horizontal (kiri-kanan)", variable=self.mirror).pack(anchor="w", pady=3)
        ttk.Checkbutton(ef, text="Flip vertical (atas-bawah)", variable=self.flip).pack(anchor="w", pady=3)

        actions = ttk.Frame(self.root)
        actions.pack(fill="x", **pad)
        self.start_btn = ttk.Button(actions, text="▶  START STREAMING", command=self.start)
        self.start_btn.pack(side="left", fill="x", expand=True, padx=(0, 5), ipady=7)
        self.stop_btn = ttk.Button(actions, text="■  STOP", command=self.stop, state="disabled")
        self.stop_btn.pack(side="left", fill="x", expand=True, padx=(5, 0), ipady=7)

        monitor = ttk.LabelFrame(self.root, text="Monitor")
        monitor.pack(fill="x", **pad)
        ttk.Label(monitor, textvariable=self.status, wraplength=460).pack(anchor="w", padx=10, pady=(8, 3))
        ttk.Label(monitor, textvariable=self.connection_text).pack(anchor="w", padx=10, pady=3)

        ttk.Label(
            self.root,
            text="Pastikan iPhone Webcam sudah menekan START dan port TCP-nya 4747.",
            foreground="#777", wraplength=470
        ).pack(anchor="w", padx=18, pady=(4, 10))

        self._mode_changed()

    def _mode_changed(self, *_):
        mode = self.mode.get()
        self.host_entry.configure(state="disabled" if mode == "USB" else "normal")

    def _post(self, kind, value):
        self.events.put((kind, value))

    def start(self):
        if self.started:
            return
        try:
            port = int(self.port.get())
            if not 1 <= port <= 65535:
                raise ValueError
            if self.mode.get() in ("Wi-Fi", "Auto") and not self.host.get().strip():
                raise ValueError
            if not self.device.get().startswith("/dev/video"):
                raise ValueError
        except ValueError:
            messagebox.showerror("Pengaturan tidak valid", "Periksa IP, port, dan device virtual camera.")
            return

        self.stop_event.clear()
        self.started = True
        self.start_btn.configure(state="disabled")
        self.stop_btn.configure(state="normal")
        self.status.set("Menyiapkan virtual camera…")
        self.worker = threading.Thread(target=self._run_stream, daemon=True)
        self.worker.start()

    def stop(self):
        if not self.started:
            return
        self.stop_event.set()
        self.status.set("Menghentikan streaming…")
        if self.active_socket:
            try:
                self.active_socket.shutdown(socket.SHUT_RDWR)
                self.active_socket.close()
            except OSError:
                pass
        self._cleanup_processes()

    def _ffmpeg_command(self, width, height, device):
        filters = [f"scale={width}:{height}:force_original_aspect_ratio=decrease",
                   f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2",
                   "setsar=1"]
        if self.mirror.get():
            filters.append("hflip")
        if self.flip.get():
            filters.append("vflip")
        filters.append("format=yuv420p")

        cmd = ["ffmpeg", "-hide_banner", "-loglevel", "warning",
               "-fflags", "nobuffer",
               "-use_wallclock_as_timestamps", "1",
               "-f", "image2pipe", "-vcodec", "mjpeg", "-i", "-",
               "-vf", ",".join(filters)]
        fps = self.output_fps.get()
        if fps == "Follow source":
            cmd += ["-vsync", "0"]
        else:
            # Optional output cap; source FPS is still measured before FFmpeg.
            cmd += ["-r", fps, "-vsync", "cfr"]
        cmd += ["-pix_fmt", "yuv420p", "-f", "v4l2", device]
        return cmd

    def _connect(self, mode, host, port):
        endpoints = []
        if mode in ("USB", "Auto"):
            endpoints.append(("127.0.0.1", port, "USB"))
        if mode in ("Wi-Fi", "Auto"):
            endpoints.append((host, port, "Wi-Fi"))
        errors = []
        for address, p, label in endpoints:
            if self.stop_event.is_set():
                raise InterruptedError
            try:
                sock = socket.create_connection((address, p), timeout=2.0)
                sock.settimeout(5.0)
                return sock, label
            except OSError as exc:
                errors.append(f"{label}: {exc}")
        raise ConnectionError(" | ".join(errors))

    def _run_stream(self):
        ffmpeg = None
        iproxy = None
        sock = None
        try:
            device = self.device.get().strip()
            if self.mode.get() in ("USB", "Auto"):
                iproxy_bin = subprocess.run(["bash", "-lc", "command -v iproxy"], capture_output=True, text=True).stdout.strip()
                if not iproxy_bin:
                    raise RuntimeError("iproxy tidak ditemukan. Install: sudo apt install libusbmuxd-tools")
                iproxy = subprocess.Popen([iproxy_bin, self.port.get(), self.port.get()],
                                          stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
                time.sleep(0.6)
                if iproxy.poll() is not None:
                    err = iproxy.stderr.read().decode(errors="replace") if iproxy.stderr else ""
                    raise RuntimeError("iproxy gagal berjalan: " + err[:300])

            if not subprocess.run(["test", "-e", device]).returncode == 0:
                raise RuntimeError(f"{device} tidak ditemukan. Muat v4l2loopback terlebih dahulu.")

            label = self.resolution.get()
            if label.startswith("640"):
                width, height = 640, 480
            elif label.startswith("1280"):
                width, height = 1280, 720
            else:
                width, height = 1920, 1080

            ffmpeg = subprocess.Popen(self._ffmpeg_command(width, height, device),
                                      stdin=subprocess.PIPE, bufsize=0)
            self.ffmpeg = ffmpeg
            time.sleep(0.35)
            if ffmpeg.poll() is not None:
                raise RuntimeError("FFmpeg gagal membuka virtual camera. Periksa device dan format V4L2.")

            self._post("status", "Menunggu koneksi iPhone…")
            while not self.stop_event.is_set():
                if ffmpeg.poll() is not None:
                    raise RuntimeError(f"FFmpeg berhenti (kode {ffmpeg.returncode})")
                try:
                    sock, link = self._connect(self.mode.get(), self.host.get().strip(), int(self.port.get()))
                    self.active_socket = sock
                    self._post("connection", "Connected")
                    self._post("status", "Streaming aktif")
                    while not self.stop_event.is_set():
                        size = struct.unpack("!I", read_exact(sock, 4))[0]
                        if size < 4 or size > MAX_FRAME:
                            raise ValueError(f"Ukuran frame JPEG tidak valid: {size}")
                        frame = read_exact(sock, size)
                        if ffmpeg.poll() is not None:
                            raise RuntimeError("FFmpeg berhenti saat streaming")
                        ffmpeg.stdin.write(frame)
                except (OSError, ConnectionError, ValueError, BrokenPipeError, struct.error) as exc:
                    if self.stop_event.is_set():
                        break
                    self._post("status", f"Koneksi terputus: {exc}. Mencoba ulang…")
                    if sock:
                        try:
                            sock.close()
                        except OSError:
                            pass
                    sock = None
                    self.active_socket = None
                    time.sleep(0.8)
        except Exception as exc:
            if not self.stop_event.is_set():
                self._post("error", str(exc))
        finally:
            if sock:
                try:
                    sock.close()
                except OSError:
                    pass
            self.active_socket = None
            if ffmpeg:
                try:
                    if ffmpeg.stdin and not ffmpeg.stdin.closed:
                        ffmpeg.stdin.close()
                    ffmpeg.wait(timeout=2)
                except Exception:
                    ffmpeg.terminate()
            if iproxy:
                iproxy.terminate()
                try:
                    iproxy.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    iproxy.kill()
            self.ffmpeg = None
            self._post("stopped", None)

    def _cleanup_processes(self):
        # Socket close wakes the worker; it owns and reaps child processes.
        pass

    def _poll_events(self):
        try:
            while True:
                kind, value = self.events.get_nowait()
                if kind == "status":
                    self.status.set(value)
                elif kind == "connection":
                    self.connection_text.set(value)
                elif kind == "error":
                    self.status.set("Error: " + value)
                    messagebox.showerror("4S Webcam", value)
                elif kind == "stopped":
                    self.started = False
                    self.start_btn.configure(state="normal")
                    self.stop_btn.configure(state="disabled")
                    if self.stop_event.is_set():
                        self.status.set("Streaming dihentikan.")
                    self.connection_text.set("Disconnected")
        except queue.Empty:
            pass
        self.root.after(150, self._poll_events)

    def close(self):
        self.stop_event.set()
        if self.active_socket:
            try:
                self.active_socket.shutdown(socket.SHUT_RDWR)
                self.active_socket.close()
            except OSError:
                pass
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    try:
        ttk.Style().theme_use("clam")
    except tk.TclError:
        pass
    WebcamGUI(root)
    root.mainloop()
