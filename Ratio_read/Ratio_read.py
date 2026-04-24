# - 각 채널은 최소 1초 간격으로만 기록
# - 채널 수가 적어 스캔이 빨라도 1초 미만 중복 기록은 하지 않는다.
# - 채널 수가 많아 전체 한 바퀴가 1초를 넘으면 실제 스캔 주기를 따른다.
# - 기록 시점에는 그래프, 게이지, 로그를 동시에 반영

import csv
import datetime
import os
from tkinter import filedialog

from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

import tkinter as tk
from tkinter import ttk, messagebox
import time
import threading
from matplotlib.ticker import MultipleLocator
from pymodbus.client import ModbusSerialClient


try:
    from serial.tools import list_ports
except Exception:
    list_ports = None


class App:
    def __init__(self, root):
        self.root = root
        self.root.title("Multi Channel Reader")
        self.root.geometry("1200x800")
        self.root.minsize(1000, 600)

        self.mb_com = tk.StringVar(value="")
        self.mb_baud = tk.IntVar(value=9600)
        self.mb_parity = tk.StringVar(value="None")
        self.mb_bytesize = tk.IntVar(value=8)
        self.mb_stopbits = tk.IntVar(value=1)
        self.mb_timeout = tk.DoubleVar(value=0.3)

        self.conn_state = False
        self.client = None
        self.scan_running = False
        self.scan_thread = None
        self.stop_event = threading.Event()
        self.enabled_channels_snapshot = []
        
        self.log_running = False
        self.log_dir = ""
        self.logging_channels = []
        self.log_buffers = {}

        self.current_view_ch = 1  
        self.channel_data = {}
        self.channel_plot_data = {}
        
        # 채널별 마지막 기록 시각
        self.last_record_time = {}
        for ch in range(1, 21):
            self.last_record_time[ch] = 0.0

        # 기록 최소 간격(초)
        self.record_interval = 1.0

        for ch in range(1,21):
            self.channel_data[ch] = {"ir": "-", "r395": "-", "r530": "-"}
        
        for ch in range(1, 21):
            self.channel_plot_data[ch] = {"ir": [],"r395": [],"r530": []}

        self.regmap = {"scale": 10.0, "addr_ir": 29, "addr_ratio": 57}
        
        # IR Size 구간
        self.ir_bins = [
            (1, 35),
            (36, 100),
            (101, 200),
            (201, 300),
            (301, 400),
            (401, 500),
            (501, 600),
            (601, 700),
            (701, 800),
            (801, 900),
            (901, 1000),
        ]

        # 채널 별 구간 카운트
        self.channel_bin_counts = {}
        for ch in range(1,21):
            self.channel_bin_counts[ch] = [0] * len(self.ir_bins)

        # 구간당 200개면 100%
        self.bin_target_count = 200
        
        self.ch_vars = {}
        for ch in range(1, 21):
            self.ch_vars[ch] = tk.StringVar(value = "Off")

        self.sn_vars = {}
        for ch in range(1, 21):
            self.sn_vars[ch] = tk.StringVar(value = f"SN_{ch:03d}")
        
        self.card_widgets = {}
        self.sn_entry_widgets  = {}
        self.top_widgets = {}
        self.rb_on_widgets = {}
        self.rb_off_widgets = {}

        self.menubar = tk.Menu(self.root)
        self.root.config(menu=self.menubar)
        self.menubar.add_command(label="통신 설정", command=self.open_comm_settings)

        # 메인 화면
        self.main_frame = tk.Frame(self.root, bg="#e9e9e9")
        self.main_frame.pack(fill="both", expand=True)

         # 하단: gauge UI 영역
        self.lower_frame = tk.Frame(self.main_frame, bg="#dcdcdc", height=55)
        self.lower_frame.pack(side="bottom", fill="x", padx=12, pady=(6, 10))
        self.lower_frame.pack_propagate(False)

        # 상단: 채널 UI 영역
        self.upper_frame = tk.Frame(self.main_frame, bg="#e9e9e9") 
        self.upper_frame.pack(side="top", fill="both", expand=True, anchor="nw", padx=20, pady=(12, 0))

        # upper_frame 안의 오른쪽 버튼 영역
        self.btn_area = tk.Frame(self.upper_frame, bg="#e9e9e9")
        self.btn_area.pack(side="top", anchor="ne", fill="x")

        # Connect 버튼
        self.btn_toggle = ttk.Button(self.btn_area, text="Connect", command=self.toggle_connection, width=14)
        self.btn_toggle.pack(side="right", padx=(8, 0))
        
        # Start 버튼
        self.btn_scan_toggle = ttk.Button(self.btn_area, text="Start", command=self.toggle_scan, width=14)
        self.btn_scan_toggle.pack(side="right")
        
        # Start log 버튼
        self.btn_log_toggle = ttk.Button(self.btn_area, text="Start log", command=self.toggle_log, width=14)
        self.btn_log_toggle.pack(side="right")

        # 버튼 아래 실제 본문 영역 (좌: 채널 / 우: 카드+그래프+화살표)
        self.content_frame = tk.Frame(self.upper_frame, bg="#e9e9e9")
        self.content_frame.pack(side="top", fill="both", expand=True, pady=(8, 0))

        # 왼쪽 채널 영역
        self.left_panel = tk.Frame(self.content_frame, bg="#e9e9e9")
        self.left_panel.pack(side="left", anchor="nw")

        # 오른쪽 표시 영역
        self.right_panel = tk.Frame(self.content_frame, bg="#e9e9e9")
        self.right_panel.pack(side="left", fill="both", expand=True, padx=(24, 0))

        self.build_channel_panel()
        self.build_view_panel()
        self.build_gauge_panel()
        self.refresh_enabled_channels_snapshot()
        self.update_view_panel()

        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    def build_channel_panel(self):
        panel = tk.Frame(self.left_panel, bg="#e9e9e9")
        panel.pack(side="left", anchor="nw", pady=0)

        for ch in range(1, 21):
            if ch <= 10:
                col_group = 0
            else:
                col_group = 1

            row_in_group = (ch - 1) % 10

            item = tk.Frame(panel, bg="#e9e9e9")

            pad_x = 25 if col_group == 0 else 5
            item.grid(row=row_in_group, column=col_group, padx=pad_x, pady=6, sticky="w")

            # Ch 라벨
            ch_label = tk.Label(item, text=f"Ch{ch}", width=5, anchor="w", bg="#e9e9e9", font=("Arial", 11, "bold"))
            ch_label.pack(side="left", padx=(0, 4))

            # 카드 프레임
            card = tk.Frame(item, bd=1, relief="solid", bg="white")
            card.pack(side="left")

            # SN 입력
            sn_entry = tk.Entry(card, textvariable=self.sn_vars[ch], width=14, justify="center", relief="flat", bg="white", font=("Arial", 10, "bold"))
            sn_entry.pack(pady=2, ipady=1)

            # 구분선
            sep = tk.Frame(card, height=1, bg="#bfbfbf")
            sep.pack(fill="x")

            # On/Off 영역
            top = tk.Frame(card, bg="white")
            top.pack(fill="x", pady=1)

            btn_frame = tk.Frame(top, bg="white")
            btn_frame.pack(anchor="center")

            # Radio 버튼
            rb_on = tk.Radiobutton(
                btn_frame,
                text="On",
                value="On",
                variable=self.ch_vars[ch],
                indicatoron=False,
                width=6,
                relief="raised",
                bd=1,
                bg="white",
                activebackground="#90ee90",
                command=lambda ch=ch: self.on_channel_state_changed(ch)
            )
            rb_on.pack(side="left")

            rb_off = tk.Radiobutton(
                btn_frame,
                text="Off",
                value="Off",
                variable=self.ch_vars[ch],
                indicatoron=False,
                width=6,
                relief="raised",
                bd=1,
                bg="white",
                activebackground="#ff9999",
                command=lambda ch=ch: self.on_channel_state_changed(ch)
            )
            rb_off.pack(side="left")

            # 위젯 저장
            self.card_widgets[ch] = card
            self.sn_entry_widgets[ch] = sn_entry
            self.top_widgets[ch] = top
            self.rb_on_widgets[ch] = rb_on
            self.rb_off_widgets[ch] = rb_off
            self.update_channel_button_color(ch)
    
    def build_view_panel(self):
        self.view_panel = tk.Frame(self.right_panel, bg="#e9e9e9")
        self.view_panel.pack(side="top", fill="both", expand=True)

        self.summary_frame = tk.Frame(self.view_panel, bg="#e9e9e9")
        self.summary_frame.pack(side="top", fill="x", pady=(10, 10))

        self.lbl_view_title = tk.Label(self.summary_frame,text="Ch1: SN_001", bg="#e9e9e9", font=("Arial", 14, "bold"))
        self.lbl_view_title.pack(pady=(4, 10))

        self.value_cards_frame = tk.Frame(self.summary_frame, bg="#e9e9e9")
        self.value_cards_frame.pack()

        self.card_ir = self._create_value_card(self.value_cards_frame, "IrSize")
        self.card_ir["frame"].pack(side="left", padx=8)

        self.card_r395 = self._create_value_card(self.value_cards_frame, "RelRatio_395")
        self.card_r395["frame"].pack(side="left", padx=8)

        self.card_r530 = self._create_value_card(self.value_cards_frame, "RelRatio_530")
        self.card_r530["frame"].pack(side="left", padx=8)

        self.lbl_ir_value = self.card_ir["value_label"]
        self.lbl_r395_value = self.card_r395["value_label"]
        self.lbl_r530_value = self.card_r530["value_label"]

        # 그래프 영역
        self.graph_outer = tk.Frame(self.view_panel, bg="#e9e9e9")
        self.graph_outer.pack(side="top", fill="both", expand=True, pady=(8, 8))

        self.graph_frame = tk.Frame(self.graph_outer, bd=1, relief="solid", bg="white")
        self.graph_frame.pack(fill="both", expand=True)

        self.fig = Figure(figsize=(6, 4), dpi=100)
        self.ax = self.fig.add_subplot(111)
        self.ax.set_facecolor("#E6E6E6")

        self.canvas = FigureCanvasTkAgg(self.fig, master=self.graph_frame)
        self.canvas_widget = self.canvas.get_tk_widget()
        self.canvas_widget.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self.redraw_graph()

        # ◀ ▶
        self.nav_frame = tk.Frame(self.view_panel, bg="#e9e9e9")
        self.nav_frame.pack(side="top", pady=(0, 8))

        self.btn_prev = tk.Button(self.nav_frame, text="◀",width=4, font=("Arial", 14, "bold"), fg="#2b5fab", command=self.show_prev_channel)
        self.btn_prev.pack(side="left", padx=15)

        self.btn_next = tk.Button(self.nav_frame, text="▶",width=4, font=("Arial", 14, "bold"), fg="#2b5fab", command=self.show_next_channel)
        self.btn_next.pack(side="left", padx=15)

    def _create_value_card(self, parent, title):
        frame = tk.Frame(parent, bd=1, relief="solid", bg="#f4f4f4", width=170, height=85)
        frame.pack_propagate(False)

        lbl_title = tk.Label(
            frame,
            text=title,
            bg="#f4f4f4",
            font=("Arial", 10, "bold")
        )
        lbl_title.pack(pady=(8, 4))

        lbl_value = tk.Label(
            frame,
            text="-",
            bg="#f4f4f4",
            font=("Arial", 18, "bold")
        )
        lbl_value.pack(pady=(0, 8))

        return {"frame": frame,"title_label": lbl_title,"value_label": lbl_value}
    
    def build_gauge_panel(self):

        self.gauge_container = tk.Frame(self.lower_frame, bg="#dcdcdc")
        self.gauge_container.pack(fill="x", padx=12, pady= 0)
        self.bin_widgets = []

        for start, end in self.ir_bins:

            item = tk.Frame(self.gauge_container, bg="#dcdcdc")
            item.pack(side="left", fill="y", expand=True, padx=2)

            lbl = tk.Label(
                item,
                text=f"{start}-{end}: 0%",
                bg="#dcdcdc",
                font=("Arial", 8)
            )
            lbl.pack(side="top", fill="x")

            outer = tk.Frame(
                item,
                bg="white",
                bd=1,
                relief="solid",
                height=16
            )
            outer.pack(side="top", fill="x", pady=(2, 0))
            outer.pack_propagate(False)

            fill = tk.Frame(
                outer,
                bg="#1f8f2e",
                width=0
            )
            fill.place(x=0, y=0, relheight=1.0, width=0)

            self.bin_widgets.append({
                "label": lbl,
                "outer": outer,
                "fill": fill,
                "range": (start, end)
            })

        self.root.after(200, self.update_gauge_panel)


    def update_view_panel(self):
        ch = self.current_view_ch
        sn = self.sn_vars[ch].get()
        data = self.channel_data[ch]

        self.lbl_view_title.config(text=f"Ch{ch}: {sn}")
        self.lbl_ir_value.config(text=f"{data['ir']}")
        self.lbl_r395_value.config(text=f"{data['r395']}")
        self.lbl_r530_value.config(text=f"{data['r530']}")

        self.update_nav_buttons()

    def redraw_graph(self):
        ch = self.current_view_ch
        plot_data = self.channel_plot_data[ch]

        x = plot_data["ir"]
        y395 = plot_data["r395"]
        y530 = plot_data["r530"]

        self.ax.clear()

        self.ax.set_title("395/ 530 Ratio", fontsize=11, fontweight="bold")
        self.ax.set_xlabel("IR Size")
        self.ax.set_ylabel("Ratio")
        self.ax.xaxis.set_major_locator(MultipleLocator(100))
        self.ax.xaxis.set_minor_locator(MultipleLocator(50))
        self.ax.minorticks_on()

        self.ax.set_xlim(0, 1000)
        self.ax.set_ylim(0, 100)
        self.ax.grid(True, which="major", linestyle="--", linewidth=0.6, alpha=0.6)
        self.ax.grid(True, which="minor", linestyle=":", linewidth=0.3, alpha=0.4)
        has_plot = False

        if x and y395:
            self.ax.scatter(x, y395, s=7, alpha=0.5,label="R395")   
            has_plot = True

        if x and y530:
            self.ax.scatter(x, y530, s=7, alpha=0.5,label="R530")
            has_plot = True
        
        if has_plot:
            self.ax.legend(loc="lower left")
        self.fig.subplots_adjust(left=0.08, right=0.96, top=0.90, bottom=0.12)
        self.canvas.draw()

    def update_nav_buttons(self):
        enabled = list(self.enabled_channels_snapshot)

        if len(enabled) <= 1:
            self.btn_prev.config(state="disabled")
            self.btn_next.config(state="disabled")
        else:
            self.btn_prev.config(state="normal")
            self.btn_next.config(state="normal")   
    
    def show_prev_channel(self):
        enabled = list(self.enabled_channels_snapshot)
        if not enabled:
            return

        if self.current_view_ch not in enabled:
            self.current_view_ch = enabled[0]
            self.update_view_panel()
            self.redraw_graph()
            self.update_gauge_panel()
            return

        idx = enabled.index(self.current_view_ch)
        idx = (idx - 1) % len(enabled)
        self.current_view_ch = enabled[idx]
        self.update_view_panel()
        self.redraw_graph()
        self.update_gauge_panel()

    def show_next_channel(self):
        enabled = list(self.enabled_channels_snapshot)
        if not enabled:
            return

        if self.current_view_ch not in enabled:
            self.current_view_ch = enabled[0]
            self.update_view_panel()
            self.redraw_graph()
            self.update_gauge_panel()
            return

        idx = enabled.index(self.current_view_ch)
        idx = (idx + 1) % len(enabled)
        self.current_view_ch = enabled[idx]
        self.update_view_panel()
        self.redraw_graph()
        self.update_gauge_panel()

    def get_slave_and_relay(self, ch):
        slave_id = 100 + (ch -1) // 5
        relay_no = (ch -1) % 5 +1
        return slave_id, relay_no

    def write_relay_command(self, slave_id, value):
        if self.client is None:
            return False

        try:
            rr = self.client.write_register(address= 0, value = value, device_id = slave_id)

            if rr is None:
                print(f"[MCU {slave_id}] relay write no response: value={value}")
                return False
            
            if rr.isError():
                print(f"[MCU {slave_id}] relay write error: value={value}")
                return False

            print(f"[MCU {slave_id}] relay write ok: value={value}")
            return True
        
        except Exception as e:
            print(f"[MCU {slave_id}] relay write exception: {e}")
            return False

    def _fc04_read_input_regs(self, slave_id, start_addr, count):
        try:
            rr = self.client.read_input_registers(address=start_addr, count=count, device_id=slave_id) 
        except Exception as e:
            return False, str(e)    

        if rr is None:
            return False, "No response (None)"

        if rr.isError():
            return False, f"Modbus error: {rr}"

        return True, rr.registers  

    def _read_ir_and_ratios(self, slave_id):
        scale = float(self.regmap["scale"])
        addr_ir = int(self.regmap["addr_ir"])
        addr_ratio = int(self.regmap["addr_ratio"]) 

        ok, regs_or_err = self._fc04_read_input_regs(slave_id, addr_ir, 1)
        if not ok:
            return False, f"IR read fail: {regs_or_err}"
        ir = int(regs_or_err[0])

        ok, regs_or_err = self._fc04_read_input_regs(slave_id, addr_ratio, 2)
        if not ok:
            return False, f"Ratio read fail: {regs_or_err}"

        r395 = regs_or_err[0] / scale
        r530 = regs_or_err[1] / scale

        return True, (ir, r395, r530)

    def read_detector_data(self, ch):
        if self.client is None:
            return False, None 

        detector_slave_id = 1

        ok, result = self._read_ir_and_ratios(detector_slave_id)
        if not ok:
            print(f'[Ch: {ch}] detector read fail: {result}')
            return False, None

        ir, r395, r530 = result
    
        print(f"[Ch{ch}] IrSize_430={ir}, IrRelRatio_395={r395:.1f}, IrRelRatio_530={r530:.1f}")
        
        return True, (ir, r395, r530)
    
    def _update_ir_bin_count(self, ch, ir):
        if ir is None:
            return
        
        for idx, (start, end) in enumerate(self.ir_bins):
            if start <= ir <= end:
                self.channel_bin_counts[ch][idx] += 1
                break

    def update_gauge_panel(self):

        ch = self.current_view_ch
        counts = self.channel_bin_counts[ch]

        for idx, widget in enumerate(self.bin_widgets):

            start, end = widget["range"]
            count = counts[idx]

            percent = int((count / self.bin_target_count) * 100)

            if percent > 100:
                percent = 100

            widget["label"].config(text=f"{start}-{end}: {percent}%")

            outer = widget["outer"]
            fill = widget["fill"]

            outer.update_idletasks()

            width = outer.winfo_width()
            if width <= 1:
                width = outer.winfo_reqwidth()
            fill_width = int(width * percent / 100)

            fill.place_configure(width=fill_width)

    def record_channel_sample(self, ch, ir, r395, r530):
        
        # 화면 표시용 데이터
        self.channel_data[ch] = {
            "ir": ir,
            "r395": f"{r395:.1f}",
            "r530": f"{r530:.1f}"
        }    

        # 그래프 데이터 누적
        self.channel_plot_data[ch]["ir"].append(ir)
        self.channel_plot_data[ch]["r395"].append(r395)
        self.channel_plot_data[ch]["r530"].append(r530)

        # 게이지 카운트 증가
        self._update_ir_bin_count(ch, ir)

        # 로그 버퍼 저장 (로그 동작 중일 때만)
        if self.log_running and ch in self.log_buffers:
            self.log_buffers[ch].append({
                "ir": ir,
                "r395": r395,
                "r530": r530,
            })
        # 현재 보고 있는 채널이면 화면 갱신
        if ch == self.current_view_ch:
            self.update_view_panel()
            self.redraw_graph()
            self.update_gauge_panel()

    def scan_one_channel(self, ch): # On 채널 스캔
        if self.client is None:
            return False, None
        
        t0 = time.perf_counter()

        slave_id, relay_no = self.get_slave_and_relay(ch)
        print(f"=== Ch{ch} scan start | MCU ={slave_id} | relay ={relay_no} ===")
        
        relay_turned_on = False

        try:
            t1 = time.perf_counter()

            '''
            # 1) Relay On
            ok = self.write_relay_command(slave_id, relay_no) # 30ms 
        
            if ok is False:
                return False, None
            
            relay_turned_on = True
            '''

            t2 = time.perf_counter()
        
            # 2) 채널 선택 후 안정화 시간
            time.sleep(0.02)

            t3 = time.perf_counter()
        
            # 3) Data read
            ok, result = self.read_detector_data(ch)
            if not ok:
                return False, None

            t4 = time.perf_counter()
        
            print(
                f"[Ch{ch}] write={(t2-t1)*1000:.1f} ms, "
                f"settle={(t3-t2)*1000:.1f} ms, "
                f"read={(t4-t3)*1000:.1f} ms, "
            )
            return True, result

        except Exception as e:
            print(f"[Ch{ch}] scan exception: {e}")
            return False, None

        finally:
            if relay_turned_on:
                ok = self.write_relay_command(slave_id, 0)

                if ok is False:
                    print(f"[Ch{ch}] relay off fail")

                time.sleep(0.02)
            
            t5 = time.perf_counter()
            print(f"[Ch{ch}] total={(t5-t0)*1000:.1f} ms")
            print(f"=== Ch{ch} scan end ===")
        
    def scan_loop(self):    # Start 클릭시 루프를 돈다
        while not self.stop_event.is_set():
            enabled_channels = list(self.enabled_channels_snapshot)
            
            if not enabled_channels:
                if self.stop_event.wait(timeout=0.2):
                    break
                continue

            for ch in enabled_channels:
                if self.stop_event.is_set():
                    break

                try:
                    ok, result = self.scan_one_channel(ch)
                    if not ok:
                        continue

                    ir, r395, r530 = result
                    now = time.time()

                    # 채널별 최소 1초 간격 기록
                    if now - self.last_record_time[ch] >= self.record_interval:
                        self.last_record_time[ch] = now
                        self.root.after(0, self.record_channel_sample, ch, ir, r395, r530)

                except Exception as e:
                    print("scan error:", e)
           
            if self.stop_event.wait(timeout=0.01):
                break

        self.scan_running = False
        self.scan_thread = None
        self.root.after(0, lambda: self.btn_scan_toggle.config(text="Start", state="normal"))

    def toggle_scan(self):      # Start/ stop 버튼 클릭
        if not self.scan_running:
            # Start
            if not self.conn_state or self.client is None:
                messagebox.showwarning("경고", "먼저 Connect 하세요.")
                return
            
            self.refresh_enabled_channels_snapshot()
            enabled = list(self.enabled_channels_snapshot) 
            
            if not enabled:
                messagebox.showwarning("경고", "On 상태인 채널이 없습니다.")
                return
            for ch in range(1, 21):
                self.last_record_time[ch] = 0.0

            self.stop_event.clear()
            self.scan_running = True    
            self.scan_thread = threading.Thread(target=self.scan_loop, daemon=True)
            self.scan_thread.start()
            self.btn_scan_toggle.config(text="Stop")

        else:
            # Stop
            self.stop_event.set()
            self.btn_scan_toggle.config(state="disabled")

    def refresh_enabled_channels_snapshot(self):    # On 채널 갱신
        enabled = []

        for ch in range(1, 21):
            if self.ch_vars[ch].get() == "On":
                enabled.append(ch)

        self.enabled_channels_snapshot = enabled

    def update_channel_button_color(self, ch):
        state = self.ch_vars[ch].get()
        card = self.card_widgets[ch]
        sn_entry = self.sn_entry_widgets[ch]
        top = self.top_widgets[ch]
        rb_on = self.rb_on_widgets[ch]
        rb_off = self.rb_off_widgets[ch]

        if state == "On":
            card_bg = "#dff5df"   # 연초록
            on_bg = "#90ee90"     # 초록 버튼
            off_bg = "white"
        else:
            card_bg = "#ffe0e0"   # 연빨강
            on_bg = "white"
            off_bg = "#ff9999"    # 빨강

        # 카드 전체 색
        card.config(bg=card_bg)
        sn_entry.config(bg=card_bg)
        top.config(bg=card_bg)

        # 버튼 색
        rb_on.config(bg=on_bg, activebackground="#90ee90", selectcolor=on_bg)
        rb_off.config(bg=off_bg, activebackground="#ff9999", selectcolor=off_bg)

    def on_channel_state_changed(self, ch):
        self.update_channel_button_color(ch)
        self.refresh_enabled_channels_snapshot()
        
        enabled = list(self.enabled_channels_snapshot)

        if enabled:
            if self.current_view_ch not in enabled:
                self.current_view_ch = enabled[0]
        else:
            self.current_view_ch = 1

        self.update_view_panel()
        self.redraw_graph()
        self.update_gauge_panel()

    def _scan_com_ports(self):
        if list_ports is None:
            return []
        ports = []
        for p in list_ports.comports():
            ports.append(p.device)
        return ports

    def open_comm_settings(self):
        win = tk.Toplevel(self.root)
        win.title("통신 설정")
        win.resizable(False, False)
        win.transient(self.root)
        win.grab_set()

        frm = tk.Frame(win, padx=12, pady=12)
        frm.pack(fill="both", expand=True)

        def add_row(row_idx, label_text, widget):
            tk.Label(frm, text=label_text, width=12, anchor="w").grid(row=row_idx, column=0, sticky="w", pady=4)
            widget.grid(row=row_idx, column=1, sticky="we", pady=4)

        # COM Port
        ports = self._scan_com_ports()
        com_cb = ttk.Combobox(frm, values=ports, textvariable=self.mb_com, width=14, state="readonly")
        
        if not self.mb_com.get() and ports:
            self.mb_com.set(ports[0])

        add_row(0, "COM Port", com_cb)

        def do_refresh():
            new_ports = self._scan_com_ports()
            com_cb["values"] = new_ports
            if new_ports:
                if self.mb_com.get() not in new_ports:
                    self.mb_com.set(new_ports[0])
            else:
                self.mb_com.set("")

        ttk.Button(frm, text="Refresh", command=do_refresh, width=10).grid(row=0, column=2, padx=(10, 0))

        # Baudrate
        baud_cb = ttk.Combobox(frm, values=[9600, 19200, 38400, 57600, 115200], textvariable=self.mb_baud, width=14, state="readonly")
        add_row(1, "Baudrate", baud_cb)

        # Parity
        parity_cb = ttk.Combobox(frm, values=["None", "Even", "Odd"], textvariable=self.mb_parity, width=14, state="readonly")
        add_row(2, "Parity", parity_cb)
        
        # ByteSize
        bytesize_cb = ttk.Combobox(frm, values=[7, 8], textvariable=self.mb_bytesize, width=14, state="readonly")
        add_row(3, "ByteSize", bytesize_cb)

        # StopBits
        stopbits_cb = ttk.Combobox(frm, values=[1, 2], textvariable=self.mb_stopbits, width=14, state="readonly")
        add_row(4, "StopBits", stopbits_cb)

        # TimeOut
        timeout_ent = tk.Entry(frm, textvariable=self.mb_timeout, width=16)
        add_row(5, "TimeOut (s)", timeout_ent)
        frm.grid_columnconfigure(1, weight=1)

        # 버튼 영역
        btn_frame = tk.Frame(win, padx=12, pady=10)
        btn_frame.pack(fill="x")

        def on_ok():
            if not self.mb_com.get().strip():
                messagebox.showwarning("경고", "COM Port를 선택하세요.")
                return
            try:
                float(self.mb_timeout.get())
            except Exception:
                messagebox.showwarning("경고", "TimeOut은 숫자여야 합니다. 예: 0.3")
                return

            win.destroy()

        def on_cancel():
            win.destroy()

        ttk.Button(btn_frame, text="OK", command=on_ok, width=12).pack(side="left")
        ttk.Button(btn_frame, text="Cancel", command=on_cancel, width=12).pack(side="right")
    
    def _safe_filename(self, name):     # 파일명에서 유효하지 않은 문자 '_' 처리
        invalid = '\\/:*?"<>|'   
        for ch in invalid:
            name = name.replace(ch, "_")

        name = name.strip()

        if not name:
            return "NO_SN"

        return name

    def save_log_buffers_to_csv(self):
        timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
        
        for ch in self.logging_channels:
            rows = self.log_buffers.get(ch, [])
            if not rows:
                continue
        
            sn = self.sn_vars[ch].get().strip()
            safe_sn = self._safe_filename(sn)

            filename = f"Ch{ch:02d}_{safe_sn}_{timestamp}.csv"
            filepath = os.path.join(self.log_dir, filename)

            rows_sorted = sorted(rows, key=lambda x: x["ir"], reverse = False)
            
            with open(filepath, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(["X", "Y1", "Y2"])

                for row in rows_sorted:
                    writer.writerow([
                        row["ir"],
                        f"{row['r395']:.1f}",
                        f"{row['r530']:.1f}",
                    ])

    def toggle_connection(self):    # 'connect' 버튼 클릭
        if not self.conn_state:
            # Connect 상태로 변경
            com_port = self.mb_com.get().strip()
            if not com_port:
                messagebox.showwarning("경고", "먼저 통신 설정에서 COM Port를 선택하세요.")
                return

            parity_map = {'None':'N', 'Even':'E', 'Odd':'O'}

            try:
                timeout_val = float(self.mb_timeout.get())

                self.client = ModbusSerialClient(
                    port = com_port,
                    baudrate = self.mb_baud.get(),
                    parity = parity_map.get(self.mb_parity.get(), "N"),
                    bytesize = self.mb_bytesize.get(),
                    stopbits = self.mb_stopbits.get(),
                    timeout = timeout_val
                )
                ok = self.client.connect()
                
                if not ok:
                    self.client = None
                    messagebox.showerror("Connect 실패", "시리얼 포트를 열지 못했습니다.")
                    return
                
                self.conn_state = True
                self.btn_toggle.config(text="Disconnect")

                messagebox.showinfo(
                    "Connect",
                    f"연결 성공\n\n"
                    f"Com Port : {self.mb_com.get()}\n"
                    f"Baudrate : {self.mb_baud.get()}\n"
                    f"Parity   : {self.mb_parity.get()}\n"
                    f"ByteSize : {self.mb_bytesize.get()}\n"
                    f"StopBits : {self.mb_stopbits.get()}\n"
                    f"Timeout  : {timeout_val} s"
                )

            except Exception as e:
                self.client = None
                self.conn_state = False
                self.btn_toggle.config(text="Connect")
                messagebox.showerror("Connect 오류", str(e))

        else: # Disconnect 상태로 변경
            if self.scan_running:
                self.stop_event.set()
                self.btn_scan_toggle.config(state="disabled")

                if self.scan_thread is not None and self.scan_thread.is_alive():
                    self.scan_thread.join(timeout=1.0)  # Wait until the thread terminates

                self.scan_running = False
                self.scan_thread = None
                self.btn_scan_toggle.config(text="Start", state="normal")
            
            if self.log_running:
                self.log_running = False

                try:
                    self.save_log_buffers_to_csv()
                except Exception as e:
                    print("log save error on disconnect:", e)

                self.logging_channels = []
                self.log_buffers = {}
                self.btn_log_toggle.config(text="Start log", state="normal")
                        
            try:
                if self.client is not None:
                    self.client.close()
            except Exception :
                pass

            self.client = None
            self.conn_state = False
            self.btn_toggle.config(text="Connect")
        
    def on_close(self):
        try:
            if self.scan_running:
                self.stop_event.set()
                if self.scan_thread is not None and self.scan_thread.is_alive():
                    self.scan_thread.join(timeout=1.0)
            
            if self.log_running:
                self.log_running = False
                try:
                    self.save_log_buffers_to_csv()
                except Exception as e:
                    print("log save error on close:", e)
                       
            if self.client is not None:
                try:
                    self.client.close()
                except Exception:
                    pass
        finally:
            self.root.destroy()    

    def toggle_log(self):           # Start/ stop log 버튼 클릭
        if not self.log_running:
            # Start log
            if not self.conn_state or self.client is None:
                messagebox.showwarning("경고", "먼저 Connect 하세요.")
                return
            
            if not self.scan_running:
                messagebox.showwarning("경고", "먼저 Scan Start 하세요.")
                return
            
            self.refresh_enabled_channels_snapshot()
            channels = list(self.enabled_channels_snapshot)

            if not channels:
                messagebox.showwarning("경고", "On 상태인 채널이 없습니다.")
                return

            selected_dir = filedialog.askdirectory(title="로그 저장 폴더 선택")
            if not selected_dir:
                return

            self.log_dir = selected_dir
            self.logging_channels = channels[:]   # 로그 시작 시점 채널 고정

            self.log_buffers = {}
            for ch in self.logging_channels:
                self.log_buffers[ch] = []
           
            self.log_running = True
            self.btn_log_toggle.config(text="Stop log")

            messagebox.showinfo(
                "Log Start",
                f"로그 시작\n\n저장 폴더: {self.log_dir}\n채널: {channels}"
            )
        else:
            # Stop log
            self.btn_log_toggle.config(state="disabled")
            self.log_running = False
            
            try:
                self.save_log_buffers_to_csv()
            except Exception as e:
                self.btn_log_toggle.config(text="Start log", state="normal")
                messagebox.showerror("로그 저장 실패", str(e))
                return
            
            self.logging_channels = []
            self.log_buffers = {}
            
            self.btn_log_toggle.config(text="Start log", state="normal")
            messagebox.showinfo("Log Stop", "로그 저장 종료")


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()