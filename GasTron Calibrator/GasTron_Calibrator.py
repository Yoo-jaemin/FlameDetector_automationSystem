import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import serial
from serial.tools import list_ports
import threading
import time
from datetime import datetime


class SerialMonitorGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Gastron Serial Monitor")

        # ===== 통신 설정 기본값 =====
        self.port_var   = tk.StringVar(value="")
        self.baud_var   = tk.StringVar(value="115200")
        self.data_var   = tk.StringVar(value="8 bit")
        self.parity_var = tk.StringVar(value="none")
        self.stop_var   = tk.StringVar(value="1 bit")
        self.flow_var   = tk.StringVar(value="none")

        # 시리얼 넘버 (우측 상단)
        self.sn_var = tk.StringVar(value="None")
        self.sn_var.trace_add("write", lambda *args: self.update_window_title())

        # 시리얼
        self.ser = None
        self.running = False

        # ===== 로그 설정 =====
        self.log_enabled     = False
        self.log_timestamp   = True     # 타임스탬프 기본 ON
        self.log_file_path   = ""
        self.log_file_handle = None

        # UI
        self.create_menu()
        self.create_main_widgets()

        self.refresh_ports()
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.update_window_title()

    # ---------------- 메뉴 ----------------
    def create_menu(self):
        menubar = tk.Menu(self.root)

        # 통신 설정
        setting_menu = tk.Menu(menubar, tearoff=0)
        setting_menu.add_command(label="통신 설정...", command=self.open_comm_dialog)
        menubar.add_cascade(label="설정", menu=setting_menu)

        # 로그 설정
        log_menu = tk.Menu(menubar, tearoff=0)
        log_menu.add_command(label="로그 설정...", command=self.open_log_dialog)
        menubar.add_cascade(label="로그", menu=log_menu)

        self.root.config(menu=menubar)

    # ---------------- 메인 UI ----------------
    def create_main_widgets(self):
        top = ttk.Frame(self.root, padding=10)
        top.pack(side=tk.TOP, fill=tk.X)

        # 오른쪽 S/N 입력
        sn_entry = ttk.Entry(top, textvariable=self.sn_var, width=12)
        sn_entry.pack(side=tk.RIGHT)
        sn_label = ttk.Label(top, text="S/N:")
        sn_label.pack(side=tk.RIGHT, padx=(0, 5))

        # Clear 버튼
        clear_btn = ttk.Button(top, text="Clear", command=self.clear_log)
        clear_btn.pack(side=tk.RIGHT, padx=(5, 10))

        # 연결 버튼
        self.connect_btn = ttk.Button(top, text="연결", width=10,
                                      command=self.toggle_connection)
        self.connect_btn.pack(side=tk.LEFT)

        # 로그창
        frame = ttk.Frame(self.root, padding=10)
        frame.pack(fill=tk.BOTH, expand=True)

        self.text = tk.Text(frame)
        self.text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        sb = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=self.text.yview)
        sb.pack(side=tk.RIGHT, fill=tk.Y)
        self.text.config(yscrollcommand=sb.set)

        # 하단: 자동 스크롤 + 송신 입력창 + Send 버튼
        bottom = ttk.Frame(self.root, padding=(10, 0, 10, 10))
        bottom.pack(side=tk.TOP, fill=tk.X)

        self.autoscroll_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(bottom, text="자동 스크롤",
                        variable=self.autoscroll_var).pack(side=tk.LEFT)

        # 송신 입력창
        ttk.Label(bottom, text=" TX: ").pack(side=tk.LEFT, padx=(15, 0))
        self.send_entry = ttk.Entry(bottom, width=40)
        self.send_entry.pack(side=tk.LEFT, padx=(0, 5))
        self.send_entry.bind("<Return>", self.send_ascii)  # 엔터로 전송

        # Send 버튼
        send_btn = ttk.Button(bottom, text="Send", command=self.send_ascii)
        send_btn.pack(side=tk.LEFT)

    # ---------------- 통신 설정 팝업 ----------------
    def open_comm_dialog(self):
        dlg = tk.Toplevel(self.root)
        dlg.title("통신 설정")
        dlg.resizable(True, True)
        dlg.grab_set()

        # 창이 커졌을 때 column 1이 넓어지도록 설정
        dlg.grid_columnconfigure(0, weight=0)   # 라벨 열
        dlg.grid_columnconfigure(1, weight=1)   # 콤보박스 열

        for r in range(7):
            dlg.grid_rowconfigure(r, weight=0)
        dlg.grid_rowconfigure(6, weight=1)      # 버튼 줄 약간 여유

        port_var   = tk.StringVar(value=self.port_var.get())
        baud_var   = tk.StringVar(value=self.baud_var.get())
        data_var   = tk.StringVar(value=self.data_var.get())
        parity_var = tk.StringVar(value=self.parity_var.get())
        stop_var   = tk.StringVar(value=self.stop_var.get())
        flow_var   = tk.StringVar(value=self.flow_var.get())

        pad = {"padx": 5, "pady": 5}

        ports = [p.device for p in list_ports.comports()]
        if not ports:
            ports = ["(없음)"]
        if not port_var.get():
            port_var.set(ports[0])

        # ----- 라벨 + 콤보박스들 (sticky="nsew" 로 확장) -----
        ttk.Label(dlg, text="포트:").grid(row=0, column=0, sticky="e", **pad)
        ttk.Combobox(dlg, textvariable=port_var, values=ports,
                     state="readonly").grid(row=0, column=1, sticky="nsew", **pad)

        ttk.Label(dlg, text="속도:").grid(row=1, column=0, sticky="e", **pad)
        ttk.Combobox(dlg, textvariable=baud_var,
                     values=["9600","19200","38400","57600",
                             "115200","230400","460800","921600"],
                     state="readonly").grid(row=1, column=1, sticky="nsew", **pad)

        ttk.Label(dlg, text="데이터비트:").grid(row=2, column=0, sticky="e", **pad)
        ttk.Combobox(dlg, textvariable=data_var,
                     values=["5 bit","6 bit","7 bit","8 bit"],
                     state="readonly").grid(row=2, column=1, sticky="nsew", **pad)

        ttk.Label(dlg, text="패리티:").grid(row=3, column=0, sticky="e", **pad)
        ttk.Combobox(dlg, textvariable=parity_var,
                     values=["none","even","odd"],
                     state="readonly").grid(row=3, column=1, sticky="nsew", **pad)

        ttk.Label(dlg, text="스탑비트:").grid(row=4, column=0, sticky="e", **pad)
        ttk.Combobox(dlg, textvariable=stop_var,
                     values=["1 bit","1.5 bit","2 bit"],
                     state="readonly").grid(row=4, column=1, sticky="nsew", **pad)

        ttk.Label(dlg, text="흐름제어:").grid(row=5, column=0, sticky="e", **pad)
        ttk.Combobox(dlg, textvariable=flow_var,
                     values=["none","RTS/CTS","XON/XOFF"],
                     state="readonly").grid(row=5, column=1, sticky="nsew", **pad)

        # ----- 버튼 줄 -----
        btn_frame = ttk.Frame(dlg)
        btn_frame.grid(row=6, column=0, columnspan=2, pady=10)

        ttk.Button(
            btn_frame,
            text="확인",
            width=8,
            command=lambda: self._apply_comm_settings(
                dlg, port_var, baud_var, data_var, parity_var, stop_var, flow_var
            )
        ).grid(row=0, column=0, padx=5)

        ttk.Button(
            btn_frame,
            text="취소",
            width=8,
            command=dlg.destroy
        ).grid(row=0, column=1, padx=5)

    def _apply_comm_settings(self, dlg, port_var, baud_var, data_var, parity_var, stop_var, flow_var):
        self.port_var.set(port_var.get())
        self.baud_var.set(baud_var.get())
        self.data_var.set(data_var.get())
        self.parity_var.set(parity_var.get())
        self.stop_var.set(stop_var.get())
        self.flow_var.set(flow_var.get())
        self.update_window_title()
        dlg.destroy()

    # ---------------- 로그 설정 팝업 (S/N + 자동 파일명) ----------------
    def open_log_dialog(self):
        dlg = tk.Toplevel(self.root)
        dlg.title("로그 설정")
        dlg.resizable(False, False)
        dlg.grab_set()

        path_var = tk.StringVar(value=self.log_file_path)
        ts_var   = tk.BooleanVar(value=self.log_timestamp)

        pad = {"padx": 5, "pady": 4}

        ttk.Label(dlg, text="로그 파일:").grid(row=0, column=0, sticky="e", **pad)
        entry = ttk.Entry(dlg, textvariable=path_var, width=40)
        entry.grid(row=0, column=1, **pad)

        def make_default_filename():
            sn = self.sn_var.get().strip() or "None"
            port = self.port_var.get().strip() or "COM"
            now_str = datetime.now().strftime("%Y%m%d_%H%M%S")
            return f"{sn}_{port}_{now_str}.log"

        def browse_file():
            default_name = make_default_filename()
            fname = filedialog.asksaveasfilename(
                title="로그 파일 저장",
                defaultextension=".log",
                filetypes=[("Log files", "*.log"), ("All files", "*.*")],
                initialfile=default_name
            )
            if fname:
                path_var.set(fname)

        ttk.Button(dlg, text="찾기", command=browse_file)\
            .grid(row=0, column=2, **pad)

        ttk.Checkbutton(dlg, text="타임스탬프(T)", variable=ts_var)\
            .grid(row=1, column=0, columnspan=3, sticky="w", padx=10, pady=5)

        btn_frame = ttk.Frame(dlg)
        btn_frame.grid(row=2, column=0, columnspan=3, pady=10)

        def on_ok():
            p = path_var.get().strip()
            if not p:
                p = make_default_filename()

            self.log_file_path = p
            self.log_timestamp = ts_var.get()
            self.log_enabled = True

            # 기존 핸들 정리
            if self.log_file_handle:
                try:
                    self.log_file_handle.close()
                except:
                    pass
                self.log_file_handle = None

            try:
                self.log_file_handle = open(self.log_file_path, "a", encoding="utf-8")
                self.text.insert(tk.END,
                                 f"[INFO] Logging to {self.log_file_path}\n")
                self.text.see(tk.END)
            except Exception as e:
                messagebox.showerror("에러", f"로그 파일을 열 수 없습니다:\n{e}")
                self.log_enabled = False
                self.log_file_handle = None

            dlg.destroy()

        def on_cancel():
            dlg.destroy()

        ttk.Button(btn_frame, text="저장", width=10,
                   command=on_ok).grid(row=0, column=1, padx=5)
        ttk.Button(btn_frame, text="취소", width=10,
                   command=on_cancel).grid(row=0, column=0, padx=5)

    # ---------------- 타이틀/포트 ----------------
    def update_window_title(self):
        sn = ""
        if hasattr(self, "sn_var"):
            sn = self.sn_var.get().strip()
            if sn.lower() == "none":
                sn = ""

        port = self.port_var.get().strip()
        baud = self.baud_var.get().strip()

        title = "Serial Monitor"

        if sn:
            title += f" - S/N: {sn}"

        if port:
            title += f" - {port}, {baud}bps"

        self.root.title(title)


    def refresh_ports(self):
        ports = [p.device for p in list_ports.comports()]
        if ports:
            self.port_var.set(ports[0])
        else:
            self.port_var.set("")

    # ---------------- 연결/해제 ----------------
    def toggle_connection(self):
        if self.ser and self.ser.is_open:
            self.disconnect_serial()
        else:
            self.connect_serial()

    def connect_serial(self):
        port = self.port_var.get()
        if not port:
            messagebox.showerror("에러", "포트를 선택하세요.")
            return

        try:
            baud = int(self.baud_var.get())
        except:
            messagebox.showerror("에러", "Baudrate 오류")
            return

        data_bits = int(self.data_var.get().split()[0])

        p = self.parity_var.get().lower()
        parity = serial.PARITY_NONE
        if p == "even":
            parity = serial.PARITY_EVEN
        elif p == "odd":
            parity = serial.PARITY_ODD

        stop = self.stop_var.get().split()[0]
        if stop == "1.5":
            stopbits = serial.STOPBITS_ONE_POINT_FIVE
        elif stop == "2":
            stopbits = serial.STOPBITS_TWO
        else:
            stopbits = serial.STOPBITS_ONE

        try:
            self.ser = serial.Serial(
                port=port,
                baudrate=baud,
                bytesize={5: serial.FIVEBITS, 6: serial.SIXBITS,
                          7: serial.SEVENBITS, 8: serial.EIGHTBITS}[data_bits],
                parity=parity,
                stopbits=stopbits,
                timeout=0.1
            )
        except Exception as e:
            messagebox.showerror("에러", f"포트 오픈 실패: {e}")
            return

        self.running = True
        self.connect_btn.config(text="해제")
        self.append_text(f"[INFO] Connected: {port} {baud}bps\n")

        threading.Thread(target=self.read_loop, daemon=True).start()

    def disconnect_serial(self):
        self.running = False
        time.sleep(0.1)

        if self.ser:
            try:
                self.ser.close()
            except:
                pass
            self.ser = None

        self.connect_btn.config(text="연결")
        self.append_text("[INFO] Disconnected.\n")

    # ---------------- 수신 루프 ----------------
    def read_loop(self):
        while self.running and self.ser and self.ser.is_open:
            try:
                if self.ser.in_waiting:
                    raw = self.ser.readline()
                    if raw:
                        text = raw.decode(errors="ignore").rstrip("\r\n")
                        self.root.after(0, self.append_text, text + "\n")
                else:
                    time.sleep(0.01)
            except Exception as e:
                self.root.after(0, self.append_text, f"[ERROR] {e}\n")
                break

        self.root.after(0, self.disconnect_serial)

    # ---------------- ASCII 송신 ----------------
    def send_ascii(self, event=None):
        data = self.send_entry.get()
        if not data:
            return

        if not (self.ser and self.ser.is_open):
            messagebox.showerror("에러", "시리얼이 연결되어 있지 않습니다.")
            return

        try:
            # 입력된 그대로 ASCII 전송 (개행 안 붙임)
            self.ser.write(data.encode("utf-8"))
            # 화면에 TX 표시
            self.append_text(f"[TX] {data}\n")
            self.send_entry.delete(0, tk.END)
        except Exception as e:
            messagebox.showerror("에러", f"전송 실패: {e}")

    # ---------------- 로그 출력/파일 기록 ----------------
    def append_text(self, msg: str):
        # 화면
        self.text.insert(tk.END, msg)
        if self.autoscroll_var.get():
            self.text.see(tk.END)

        # 파일
        if self.log_enabled and self.log_file_handle:
            try:
                line = msg
                if self.log_timestamp:
                    s = msg.rstrip("\r\n")
                    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    line = f"{ts}, {s}\n"
                self.log_file_handle.write(line)
                self.log_file_handle.flush()
            except Exception as e:
                self.log_enabled = False
                self.text.insert(tk.END, f"[ERROR] 로그 파일 기록 실패: {e}\n")
                self.text.see(tk.END)

    def clear_log(self):
        self.text.delete("1.0", tk.END)

    # ---------------- 종료 ----------------
    def on_close(self):
        self.running = False
        if self.ser and self.ser.is_open:
            self.ser.close()
        if self.log_file_handle:
            try:
                self.log_file_handle.close()
            except:
                pass
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    app = SerialMonitorGUI(root)
    root.mainloop()
