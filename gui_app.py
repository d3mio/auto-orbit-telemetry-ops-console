import time
import random
import threading
import tkinter as tk
from tkinter import messagebox
import customtkinter as ctk
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import numpy as np

# Configure CustomTkinter Appearance
ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

class CircularGauge(tk.Canvas):
    """High-performance custom circular gauge canvas for telemetry metrics."""
    def __init__(self, parent, size=140, title="CPU Load", unit="%"):
        super().__init__(parent, width=size, height=size, bg="#212121", highlightthickness=0)
        self.size = size
        self.title = title
        self.unit = unit
        self.value = 0.0
        self.draw_gauge()

    def set_value(self, val):
        self.value = max(0.0, min(100.0, val))
        self.draw_gauge()

    def draw_gauge(self):
        self.delete("all")
        center = self.size / 2
        radius = (self.size / 2) - 15
        
        # Outer track
        self.create_arc(
            center - radius, center - radius,
            center + radius, center + radius,
            start=-225, extent=270,
            style="arc", outline="#2a2a2a", width=10
        );
        
        # Value arc
        extent = -270 * (self.value / 100.0)
        color = "#00E676" if self.value < 75 else ("#FFEA00" if self.value < 90 else "#FF1744")
        self.create_arc(
            center - radius, center - radius,
            center + radius, center + radius,
            start=-225, extent=extent,
            style="arc", outline=color, width=10
        );
        
        # Text display
        self.create_text(
            center, center - 10,
            text=f"{self.value:.1f}{self.unit}",
            fill="#ffffff", font=("Segoe UI", 14, "bold"
        )
        self.create_text(
            center, center + 15,
            text=self.title,
            fill="#888888", font=("Segoe UI", 9)
        )


class OrbitTelemetryStudio(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Orbit Telemetry & Multi-Cloud Cost Operations Studio")
        self.geometry("1350x850")
        self.minsize(1100, 750)

        # Telemetry State
        self.is_streaming = True
        self.active_provider = "AWS US-East"
        self.history_len = 30
        self.time_steps = [f"{i}s" for i in range(self.history_len)]
        self.cpu_history = [random.uniform(20, 50) for _ in range(self.history_len)]
        self.mem_history = [random.uniform(40, 60) for _ in range(self.history_len)]
        
        # Build UI layout
        self.setup_grid()
        self.create_sidebar()
        self.create_header()
        self.create_dashboard_content()
        
        # Start background thread for real-time telemetry
        self.telemetry_thread = threading.Thread(target=self.stream_telemetry, daemon=True)
        self.telemetry_thread.start()

    def setup_grid(self):
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(1, weight=1)

    def create_sidebar(self):
        self.sidebar_frame = ctk.CTkFrame(self, width=240, corner_radius=0, fg_color="#181818")
        self.sidebar_frame.grid(row=0, column=0, rowspan=2, sticky="nsew")
        self.sidebar_frame.grid_rowconfigure(7, weight=1)

        # Logo / Title
        self.logo_label = ctk.CTkLabel(
            self.sidebar_frame, text="🪐 ORBIT STUDIO",
            font=ctk.CTkFont(family="Segoe UI", size=20, weight="bold"),
            text_color="#00E676"
        )
        self.logo_label.grid(row=0, column=0, padx=20, pady=(30, 20), sticky="w")

        # Navigation Buttons
        nav_items = [
            ("📊 Live Telemetry", self.nav_telemetry),
            ("☁️ Cloud Cost Ops", self.nav_costs),
            ("⚡ Node Clusters", self.nav_clusters),
            ("🔒 Security & IAM", self.nav_security),
            ("⚙️ Engine Config", self.nav_config)
        ]
        
        self.nav_buttons = []
        for idx, (text, cmd) in enumerate(nav_items, start=1):
            btn = ctk.CTkButton(
                self.sidebar_frame, text=text, command=cmd,
                anchor="w", fg_color="transparent", text_color="#cccccc",
                hover_color="#2a2a2a", font=ctk.CTkFont(size=14)
            )
            btn.grid(row=idx, column=0, padx=15, pady=6, sticky="ew")
            self.nav_buttons.append(btn)

        # System Status Box in Sidebar
        self.status_box = ctk.CTkFrame(self.sidebar_frame, fg_color="#212121", corner_radius=8)
        self.status_box.grid(row=8, column=0, padx=15, pady=20, sticky="ew")
        
        ctk.CTkLabel(self.status_box, text="Engine Core: ACTIVE", font=ctk.CTkFont(size=11, weight="bold"), text_color="#00E676").pack(padx=10, pady=(10, 2))
        ctk.CTkLabel(self.status_box, text="Stream: WebSocket 1Gbps", font=ctk.CTkFont(size=10), text_color="#888888").pack(padx=10, pady=(0, 10))

    def create_header(self):
        self.header_frame = ctk.CTkFrame(self, height=70, corner_radius=0, fg_color="#1e1e1e")
        self.header_frame.grid(row=0, column=1, sticky="nsew")
        self.header_frame.grid_columnconfigure(3, weight=1)

        # Cloud Provider Dropdown
        self.cloud_label = ctk.CTkLabel(self.header_frame, text="Cloud Zone:", font=ctk.CTkFont(size=13))
        self.cloud_label.grid(row=0, column=0, padx=(20, 10), pady=18)
        
        self.cloud_select = ctk.CTkComboBox(
            self.header_frame, values=["AWS US-East", "Azure West Europe", "GCP Multi-Region", "Hybrid Bare-Metal"],
            command=self.on_cloud_change, width=180
        )
        self.cloud_select.grid(row=0, column=1, padx=5, pady=18)
        self.cloud_select.set("AWS US-East")

        # Live Stream Toggle Button
        self.stream_btn = ctk.CTkButton(
            self.header_frame, text="⏸ Pause Stream", fg_color="#FF9800", hover_color="#F57C00",
            text_color="#000000", font=ctk.CTkFont(weight="bold"), width=130, command=self.toggle_stream
        )
        self.stream_btn.grid(row=0, column=2, padx=15, pady=18)

        # Quick Action Export
        self.export_btn = ctk.CTkButton(
            self.header_frame, text="📥 Export Report", fg_color="#2b2b2b", hover_color="#3b3b3b",
            width=130, command=self.export_report
        )
        self.export_btn.grid(row=0, column=4, padx=20, pady=18)

    def create_dashboard_content(self):
        self.content_frame = ctk.CTkFrame(self, corner_radius=0, fg_color="#121212")
        self.content_frame.grid(row=1, column=1, sticky="nsew")
        self.content_frame.grid_columnconfigure(0, weight=1)
        self.content_frame.grid_rowconfigure(1, weight=1)

        # Top Metrics / Gauges Frame
        gauges_frame = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        gauges_frame.grid(row=0, column=0, padx=20, pady=(20, 10), sticky="ew")
        gauges_frame.grid_columnconfigure((0, 1, 2, 3), weight=1)

        self.gauge_cpu = CircularGauge(gauges_frame, size=150, title="CPU Utilization", unit="%")
        self.gauge_cpu.grid(row=0, column=0, padx=10, pady=5)

        self.gauge_mem = CircularGauge(gauges_frame, size=150, title="Memory Load", unit="%")
        self.gauge_mem.grid(row=0, column=1, padx=10, pady=5)

        self.gauge_net = CircularGauge(gauges_frame, size=150, title="Network I/O", unit="GB/s")
        self.gauge_net.grid(row=0, column=2, padx=10, pady=5)

        self.gauge_cost = CircularGauge(gauges_frame, size=150, title="Budget Burn Rate", unit="%")
        self.gauge_cost.grid(row=0, column=3, padx=10, pady=5)
        self.gauge_cost.set_value(68.4)

        # Analytics Visuals / Matplotlib Chart Frame
        charts_frame = ctk.CTkFrame(self.content_frame, fg_color="#1b1b1b", corner_radius=12)
        charts_frame.grid(row=1, column=0, padx=20, pady=(10, 20), sticky="nsew")
        charts_frame.grid_columnconfigure(0, weight=1)
        charts_frame.grid_rowconfigure(0, weight=1)

        # Matplotlib Embedded Figure
        plt.style.use("dark_background")
        self.fig, self.ax = plt.subplots(figsize=(10, 3.8), dpi=100)
        self.fig.patch.set_facecolor('#1b1b1b')
        self.ax.set_facecolor('#1b1b1b')

        self.line_cpu, = self.ax.plot(self.time_steps, self.cpu_history, label="CPU Load (%)", color="#00E676", linewidth=2)
        self.line_mem, = self.ax.plot(self.time_steps, self.mem_history, label="Memory (%) d", color="#00B0FF", linewidth=2)
        
        self.ax.set_title("Real-Time Telemetry Stream & Load Analytics", fontsize=12, color="#ffffff", pad=10)
        self.ax.set_ylim(0, 100)
        self.ax.set_xticks([])
        self.ax.tick_params(axis='y', colors='#888888')
        self.ax.spines['top'].set_visible(False)
        self.ax.spines['right'].set_visible(False)
        self.ax.spines['left'].set_color('#333333')
        self.ax.spines['bottom'].set_color('#333333')
        self.ax.legend(loc="upper right", facecolor='#212121', edgecolor='none', labelcolor='#ffffff')
        self.fig.tight_layout()

        self.canvas_chart = FigureCanvasTkAgg(self.fig, master=charts_frame)
        self.canvas_chart.draw()
        self.canvas_chart.get_tk_widget().grid(row=0, column=0, padx=15, pady=15, sticky="nsew")

    def toggle_stream(self):
        self.is_streaming = not self.is_streaming
        if self.is_streaming:
            self.stream_btn.configure(text="⏸ Pause Stream", fg_color="#FF9800", hover_color="#F57C00")
        else:
            self.stream_btn.configure(text="▶ Resume Stream", fg_color="#00E676", hover_color="#00C853")

    def on_cloud_change(self, choice):
        self.active_provider = choice
        messagebox.showinfo("Cloud Zone Switched", f"Successfully attached telemetry hooks to {choice}.")

    def export_report(self):
        messagebox.showinfo("Report Exported", "Telemetry & Multi-Cloud Cost Operations audit report successfully generated to local disk.")

    def nav_telemetry(self):
        pass

    def nav_costs(self):
        messagebox.showinfo("Multi-Cloud Cost Ops", "Opening granular cost breakdown across AWS, Azure, and GCP clusters.")

    def nav_clusters(self):
        messagebox.showinfo("Node Clusters", "Kubernetes multi-region control plane active. 148 Pods running healthy.")

    def nav_security(self):
        messagebox.showinfo("Security & IAM", "Zero vulnerability anomalies detected by Orbit Sentinel AI.")

    def nav_config(self):
        messagebox.showinfo("Engine Configuration", "Telemetry sampling rate: 1000ms. Compression: LZ4 enabled.")

    def stream_telemetry(self):
        while True:
            time.sleep(1.0)
            if not self.is_streaming:
                continue
            
            # Generate simulated telemetry data points
            new_cpu = random.uniform(15, 85)
            new_mem = random.uniform(35, 75)
            new_net = random.uniform(1.2, 8.9)
            
            self.cpu_history.pop(0)
            self.cpu_history.append(new_cpu)
            
            self.mem_history.pop(0)
            self.mem_history.append(new_mem)

            # Thread-safe UI update via after()
            self.after(0, self.update_ui_metrics, new_cpu, new_mem, new_net)

    def update_ui_metrics(self, cpu, mem, net):
        self.gauge_cpu.set_value(cpu)
        self.gauge_mem.set_value(mem)
        self.gauge_net.set_value(net * 10)
        
        # Update plot
        self.line_cpu.set_ydata(self.cpu_history)
        self.line_mem.set_ydata(self.mem_history)
        self.canvas_chart.draw()


if __name__ == "__main__":
    app = OrbitTelemetryStudio()
    app.mainloop()
