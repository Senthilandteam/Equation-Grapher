# colorful_equation_grapher.py
import tkinter as tk
from tkinter import ttk, messagebox, colorchooser, filedialog
from datetime import datetime
import pickle
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import sympy as sp
import os

# Optional Pillow for better image handling (used for background/thumbnail)
try:
    from PIL import Image, ImageTk
    PIL_AVAILABLE = True
except Exception:
    PIL_AVAILABLE = False

class EquationGrapherApp:
    def __init__(self, root):
        self.root = root
        self.root.title("🎨📈 Fancy Equation Grapher")
        self.history = []
        self.bg_image = None      # PIL image reference or PhotoImage
        self.bg_image_path = None
        self.thumbnail = None     # thumbnail for any loaded picture

        self.create_styles()
        self.create_widgets()
        self.load_history_file()
        self.update_history_list()
        self.load_example("x^2")

        # Variables for panning
        self._drag_start_x = None
        self._drag_start_y = None

    def create_styles(self):
        self.style = ttk.Style()
        # Base theme
        self.style.theme_use('clam')

        # General
        self.style.configure("TLabel", font=("Segoe UI", 10))
        self.style.configure("Header.TLabel", font=("Segoe UI", 18, "bold"), foreground="#14213d")
        self.style.configure("SubHeader.TLabel", font=("Segoe UI", 11), foreground="#444")

        # Buttons
        self.style.configure("Primary.TButton", font=("Segoe UI", 11, "bold"), padding=6)
        self.style.configure("Accent.TButton", font=("Segoe UI", 10, "bold"), padding=6)
        self.style.map("Accent.TButton", background=[('active', '#ffb86b'), ('!active', '#ff8c42')])

        # Entry style
        self.style.configure("TEntry", padding=6, font=("Courier New", 12))

        # Frames
        self.style.configure("Panel.TFrame", background="#f8fbff")
        self.style.configure("Graph.TFrame", background="#0f1724")
        self.style.configure("History.TFrame", background="#fffaf0")

    def create_widgets(self):
        self.root.configure(bg="#f8fbff")
        # Create a top gradient header using a Canvas
        header_canvas = tk.Canvas(self.root, height=80, highlightthickness=0)
        header_canvas.pack(fill="x", padx=0, pady=(10, 6))
        self._draw_gradient_header(header_canvas, "#ff8c42", "#6a11cb", "#2575fc")
        header_canvas.create_text(60, 40, text="🎨 Equation Grapher", anchor="w",
                                  font=("Segoe UI", 20, "bold"), fill="white")
        header_canvas.create_text(420, 40, text="Visualise functions • Save history • Add images",
                                  anchor="w", font=("Segoe UI", 11), fill="white")

        # Main frame
        self.main_frame = ttk.Frame(self.root, style="Panel.TFrame", padding=12)
        self.main_frame.pack(fill="both", expand=True, padx=12, pady=(6,12))

        # Left: input & controls
        self.control_frame = ttk.Frame(self.main_frame, style="Panel.TFrame", padding=10)
        self.control_frame.grid(row=0, column=0, sticky="nsew", padx=(0,12))
        # Right: plot area
        self.plot_frame = ttk.Frame(self.main_frame, style="Graph.TFrame", padding=8)
        self.plot_frame.grid(row=0, column=1, sticky="nsew")

        self.main_frame.columnconfigure(1, weight=3)
        self.main_frame.columnconfigure(0, weight=1)
        self.main_frame.rowconfigure(0, weight=1)

        # Input Widgets
        title = ttk.Label(self.control_frame, text="🔢 Enter Equation", style="Header.TLabel")
        title.pack(anchor="w", pady=(0,8))

        self.equation_var = tk.StringVar()
        self.equation_entry = ttk.Entry(self.control_frame, textvariable=self.equation_var, width=28, style="TEntry")
        self.equation_entry.pack(fill="x", pady=(0,10))
        self.equation_entry.bind("<Return>", lambda e: self.plot_equation())

        range_frame = ttk.Frame(self.control_frame)
        range_frame.pack(fill="x", pady=(6,10))

        ttk.Label(range_frame, text="Min X").grid(row=0, column=0, sticky="w")
        ttk.Label(range_frame, text="Max X").grid(row=0, column=1, sticky="w", padx=(8,0))
        self.min_x_var = tk.StringVar(value="-10")
        self.max_x_var = tk.StringVar(value="10")
        self.min_x_entry = ttk.Entry(range_frame, textvariable=self.min_x_var, width=12, style="TEntry")
        self.min_x_entry.grid(row=1, column=0, sticky="w")
        self.max_x_entry = ttk.Entry(range_frame, textvariable=self.max_x_var, width=12, style="TEntry")
        self.max_x_entry.grid(row=1, column=1, sticky="w", padx=(8,0))

        # Color and plot buttons
        color_frame = ttk.Frame(self.control_frame)
        color_frame.pack(fill="x", pady=(12,10))
        ttk.Label(color_frame, text="Line color:").grid(row=0, column=0, sticky="w")
        self.line_color_var = tk.StringVar(value="#6a11cb")
        self.color_preview = tk.Canvas(color_frame, width=40, height=22, bg=self.line_color_var.get(), highlightthickness=1)
        self.color_preview.grid(row=1, column=1, padx=(8,6), sticky="w")
        self.color_button = ttk.Button(color_frame, text="Pick", command=self.pick_color, style="Accent.TButton")
        self.color_button.grid(row=1, column=2, sticky="w")

        self.plot_button = ttk.Button(self.control_frame, text="📈 Plot Graph", command=self.plot_equation, style="Primary.TButton")
        self.plot_button.pack(fill="x", pady=(8,6))

        # Fun decoration: load image behind graph
        img_frame = ttk.Frame(self.control_frame)
        img_frame.pack(fill="x", pady=(12,10))
        ttk.Label(img_frame, text="🖼️ Graph Background / Thumbnail", style="SubHeader.TLabel").pack(anchor="w")
        load_bg_btn = ttk.Button(img_frame, text="Load Image (background)", command=self.load_background_image, style="Accent.TButton")
        load_bg_btn.pack(fill="x", pady=(6,4))
        load_thumb_btn = ttk.Button(img_frame, text="Load Thumbnail (side)", command=self.load_thumbnail_image, style="Accent.TButton")
        load_thumb_btn.pack(fill="x")

        # Theme switcher
        theme_frame = ttk.Frame(self.control_frame)
        theme_frame.pack(fill="x", pady=(12,6))
        ttk.Label(theme_frame, text="Theme:", font=("Segoe UI", 10, "bold")).grid(row=0, column=0, sticky="w")
        self.theme_var = tk.StringVar(value="dark")
        dark_rb = ttk.Radiobutton(theme_frame, text="Dark", variable=self.theme_var, value="dark", command=self.apply_theme)
        light_rb = ttk.Radiobutton(theme_frame, text="Light", variable=self.theme_var, value="light", command=self.apply_theme)
        dark_rb.grid(row=0, column=1, padx=6)
        light_rb.grid(row=0, column=2, padx=6)

        # Examples
        ttk.Label(self.control_frame, text="💡 Examples:", style="SubHeader.TLabel").pack(anchor="w", pady=(10,6))
        examples = ["x^2", "sin(x)", "cos(x)", "exp(x)", "log(x)", "abs(x)", "sqrt(x)"]
        eg_frame = ttk.Frame(self.control_frame)
        eg_frame.pack(fill="x")
        for eq in examples:
            b = ttk.Button(eg_frame, text=eq, width=8, command=lambda e=eq: self.load_example(e), style="Accent.TButton")
            b.pack(side="left", padx=4, pady=4)

        # History area (bottom-left)
        hist_title = ttk.Label(self.control_frame, text="📚 History", style="Header.TLabel")
        hist_title.pack(anchor="w", pady=(12,6))
        self.history_frame = ttk.Frame(self.control_frame, style="History.TFrame", padding=6)
        self.history_frame.pack(fill="both", expand=True)

        self.history_listbox = tk.Listbox(self.history_frame, height=8, font=("Courier New", 11), bg="#fffaf0")
        self.history_listbox.pack(side="left", fill="both", expand=True)
        self.history_listbox.bind("<<ListboxSelect>>", self.on_history_select)
        scrollbar = ttk.Scrollbar(self.history_frame, orient="vertical", command=self.history_listbox.yview)
        scrollbar.pack(side="right", fill="y")
        self.history_listbox.config(yscrollcommand=scrollbar.set)

        hist_btns = ttk.Frame(self.control_frame)
        hist_btns.pack(fill="x", pady=(8,0))
        ttk.Button(hist_btns, text="Load", command=self.load_selected_history, style="Primary.TButton").pack(side="left", padx=4)
        ttk.Button(hist_btns, text="Delete", command=self.delete_selected_history, style="Accent.TButton").pack(side="left", padx=4)
        ttk.Button(hist_btns, text="Clear All", command=self.clear_history, style="Accent.TButton").pack(side="left", padx=4)
        ttk.Button(hist_btns, text="Export", command=self.export_history, style="Primary.TButton").pack(side="left", padx=4)
        ttk.Button(hist_btns, text="Import", command=self.import_history, style="Primary.TButton").pack(side="left", padx=4)

        # status message
        self.message_var = tk.StringVar()
        self.message_label = ttk.Label(self.control_frame, textvariable=self.message_var, font=("Segoe UI", 10, "italic"))
        self.message_label.pack(pady=(8,2))

        # Plot panel (right)
        self.create_graph_panel()

    def _draw_gradient_header(self, canvas, *colors):
        """Draw a horizontal gradient across the header canvas using rectangles."""
        width = self.root.winfo_screenwidth()
        canvas_width = max(width, 800)
        canvas.delete("all")
        steps = 200
        w = canvas_width / steps
        for i in range(steps):
            # interpolate colors
            t = i / (steps - 1)
            # create a three-color blend (first->second for first half, second->third for second half)
            if t < 0.5:
                a = t * 2
                c1 = self._hex_to_rgb(colors[0])
                c2 = self._hex_to_rgb(colors[1])
                rgb = self._interp_rgb(c1, c2, a)
            else:
                a = (t - 0.5) * 2
                c2 = self._hex_to_rgb(colors[1])
                c3 = self._hex_to_rgb(colors[2])
                rgb = self._interp_rgb(c2, c3, a)
            hexc = self._rgb_to_hex(rgb)
            canvas.create_rectangle(i*w, 0, (i+1)*w, 80, outline=hexc, fill=hexc)

    def _hex_to_rgb(self, h):
        h = h.lstrip('#')
        return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))

    def _rgb_to_hex(self, rgb):
        return '#%02x%02x%02x' % (int(rgb[0]), int(rgb[1]), int(rgb[2]))

    def _interp_rgb(self, a, b, t):
        return (a[0] + (b[0]-a[0])*t, a[1] + (b[1]-a[1])*t, a[2] + (b[2]-a[2])*t)

    def create_graph_panel(self):
        # Setup matplotlib figure with dark theme initially
        self.fig, self.ax = plt.subplots(figsize=(7,5))
        self.apply_plot_style(dark=True)
        self.canvas = FigureCanvasTkAgg(self.fig, master=self.plot_frame)
        self.canvas.draw()
        self.canvas_widget = self.canvas.get_tk_widget()
        self.canvas_widget.pack(fill="both", expand=True)

        # Small overlay controls on top-right for clearing and saving image
        overlay = tk.Frame(self.plot_frame, bg="", bd=0)
        overlay.place(relx=0.01, rely=0.01, anchor="nw")
        ttk.Button(overlay, text="🗑 Clear", command=self.clear_graph, style="Accent.TButton").pack(side="left", padx=6)
        ttk.Button(overlay, text="💾 Save image", command=self.save_plot_image, style="Primary.TButton").pack(side="left", padx=6)
        ttk.Button(overlay, text="🖼 Toggle BG", command=self.toggle_background, style="Accent.TButton").pack(side="left", padx=6)

        # Connect mpl events
        self.canvas.mpl_connect("scroll_event", self.on_scroll)
        self.canvas.mpl_connect("button_press_event", self.on_button_press)
        self.canvas.mpl_connect("button_release_event", self.on_button_release)
        self.canvas.mpl_connect("motion_notify_event", self.on_motion)

    def apply_plot_style(self, dark=True):
        # Configure plot background and colours
        if dark:
            self.fig.patch.set_facecolor('#0f1724')
            self.ax.set_facecolor('#071428')
            tick_color = 'white'
            spine_color = 'white'
            title_color = 'white'
            grid_col = '#1f2a44'
        else:
            self.fig.patch.set_facecolor('#ffffff')
            self.ax.set_facecolor('#f7fbff')
            tick_color = '#222222'
            spine_color = '#222222'
            title_color = '#14213d'
            grid_col = '#e6e9ef'

        self.ax.clear()
        self.ax.tick_params(colors=tick_color)
        for side in ['bottom','top','left','right']:
            self.ax.spines[side].set_color(spine_color)
        self.ax.xaxis.label.set_color(tick_color)
        self.ax.yaxis.label.set_color(tick_color)
        self.ax.title.set_color(title_color)
        self.ax.grid(True, color=grid_col)

    def apply_theme(self):
        theme = self.theme_var.get()
        if theme == "dark":
            self.apply_plot_style(dark=True)
        else:
            self.apply_plot_style(dark=False)
        # re-draw existing lines if any
        self.canvas.draw_idle()
        self.show_message(f"Applied {theme} theme")

    def pick_color(self):
        color_code = colorchooser.askcolor(title="Choose Line Color", initialcolor=self.line_color_var.get())
        if color_code[1]:
            self.line_color_var.set(color_code[1])
            self.color_preview.config(bg=color_code[1])

    def plot_equation(self):
        equation = self.equation_var.get().strip()
        if not equation:
            self.show_message("Please enter an equation", error=True)
            return

        try:
            min_x = float(self.min_x_var.get())
            max_x = float(self.max_x_var.get())
        except ValueError:
            self.show_message("Min X and Max X must be valid numbers", error=True)
            return

        if min_x >= max_x:
            self.show_message("Min X must be less than Max X", error=True)
            return

        eq_for_sympy = equation.replace('^', '**')
        x = sp.symbols('x')
        try:
            expr = sp.sympify(eq_for_sympy)
        except (sp.SympifyError, TypeError):
            self.show_message("Invalid mathematical expression", error=True)
            return

        x_vals = np.linspace(min_x, max_x, 1200)
        f = sp.lambdify(x, expr, modules=["numpy"])

        try:
            y_vals = f(x_vals)
        except Exception as e:
            self.show_message(f"Error evaluating function: {e}", error=True)
            return

        y_vals = np.array(y_vals, dtype=np.complex128)
        real_mask = np.isfinite(y_vals.real)
        imag_mask = y_vals.imag == 0
        mask = real_mask & imag_mask

        if not np.any(mask):
            self.show_message("Function has no valid real outputs in this range", error=True)
            return

        # Plot
        color = self.line_color_var.get()
        self.ax.plot(x_vals[mask], y_vals.real[mask], color=color, linewidth=2.2, label=equation)
        self.ax.legend(loc="upper left", facecolor="#ffffff", framealpha=0.85, edgecolor=color, fontsize=10)
        # if background image set, draw it first (as an axes image)
        if self.bg_image is not None:
            self._draw_background_image_on_axes()

        self.canvas.draw_idle()

        # Save to history (avoid duplicates)
        if not self.history or (self.history and self.history[-1]["equation"] != equation):
            self.history.append({"equation": equation,
                                 "min_x": min_x,
                                 "max_x": max_x,
                                 "color": color,
                                 "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                                 "bg_image": self.bg_image_path})
            self.update_history_list()
            self.save_history_file()

        self.show_message(f"Plotted: {equation}")

    def _draw_background_image_on_axes(self):
        try:
            # if PIL available and bg_image is PIL Image
            if PIL_AVAILABLE and isinstance(self.bg_image, Image.Image):
                # Convert to array and show
                self.ax.imshow(self.bg_image, extent=self.ax.get_xlim() + self.ax.get_ylim(), aspect='auto', zorder=-10, alpha=0.25)
            else:
                # If it's a PhotoImage (tk), skip - matplotlib expects numpy arr. So attempt to load via PIL if possible.
                if self.bg_image_path and PIL_AVAILABLE:
                    img = Image.open(self.bg_image_path).convert("RGBA")
                    arr = np.array(img)
                    self.ax.imshow(arr, extent=self.ax.get_xlim() + self.ax.get_ylim(), aspect='auto', zorder=-10, alpha=0.25)
        except Exception:
            # fail silently for background drawing
            pass

    def clear_graph(self):
        self.apply_plot_style(dark=(self.theme_var.get()=="dark"))
        self.bg_image = None
        self.bg_image_path = None
        self.ax.clear()
        self.apply_plot_style(dark=(self.theme_var.get()=="dark"))
        self.ax.set_title('Mathematical Function Graph')
        self.ax.set_xlabel('x')
        self.ax.set_ylabel('f(x)')
        self.canvas.draw_idle()
        self.show_message("Graph cleared")

    def update_history_list(self):
        self.history_listbox.delete(0, tk.END)
        for item in self.history:
            display = f"{item['equation']}  |  [{item['min_x']}, {item['max_x']}]  •  {item['timestamp']}"
            self.history_listbox.insert(tk.END, display)

    def on_history_select(self, event):
        sel = event.widget.curselection()
        if not sel:
            return
        idx = sel[0]
        item = self.history[idx]
        self.equation_var.set(item["equation"])
        self.min_x_var.set(str(item["min_x"]))
        self.max_x_var.set(str(item["max_x"]))
        self.line_color_var.set(item["color"])
        self.color_preview.config(bg=item["color"])
        # If the history entry had an associated background image, show thumbnail
        if item.get("bg_image"):
            self.bg_image_path = item["bg_image"]
            try:
                if PIL_AVAILABLE and os.path.exists(self.bg_image_path):
                    img = Image.open(self.bg_image_path)
                    img.thumbnail((160, 120))
                    self.thumbnail = ImageTk.PhotoImage(img)
                    self.show_thumbnail_popup(self.thumbnail, title="Background image (from history)")
            except Exception:
                pass
        self.show_message("Loaded equation from history")

    def load_selected_history(self):
        sel = self.history_listbox.curselection()
        if not sel:
            self.show_message("No history selected", error=True)
            return
        idx = sel[0]
        item = self.history[idx]
        self.equation_var.set(item["equation"])
        self.min_x_var.set(str(item["min_x"]))
        self.max_x_var.set(str(item["max_x"]))
        self.line_color_var.set(item["color"])
        self.color_preview.config(bg=item["color"])
        if item.get("bg_image") and PIL_AVAILABLE and os.path.exists(item["bg_image"]):
            self.load_background_image(path=item["bg_image"])
        self.show_message("Loaded selected history item")

    def delete_selected_history(self):
        selection = self.history_listbox.curselection()
        if not selection:
            self.show_message("No history selected to delete", error=True)
            return
        idx = selection[0]
        del self.history[idx]
        self.update_history_list()
        self.save_history_file()
        self.show_message("Deleted selected history")

    def clear_history(self):
        if messagebox.askyesno("Confirm Clear", "Clear all equation history?"):
            self.history.clear()
            self.update_history_list()
            self.save_history_file()
            self.show_message("Cleared all history")

    def export_history(self):
        if not self.history:
            self.show_message("No history to export", error=True)
            return
        path = filedialog.asksaveasfilename(defaultextension=".pkl", filetypes=[("Pickle Files", "*.pkl")])
        if path:
            try:
                with open(path, "wb") as f:
                    pickle.dump(self.history, f)
                self.show_message(f"Exported history to {path}")
            except Exception as e:
                self.show_message(f"Export failed: {e}", error=True)

    def import_history(self):
        path = filedialog.askopenfilename(filetypes=[("Pickle Files", "*.pkl")])
        if path:
            try:
                with open(path, "rb") as f:
                    imported = pickle.load(f)
                if isinstance(imported, list):
                    self.history.extend(imported)
                    self.update_history_list()
                    self.save_history_file()
                    self.show_message(f"Imported history from {path}")
                else:
                    self.show_message("Invalid history file", error=True)
            except Exception as e:
                self.show_message(f"Import failed: {e}", error=True)

    def save_history_file(self):
        try:
            with open("equation_history.pkl", "wb") as f:
                pickle.dump(self.history, f)
        except Exception:
            pass

    def load_history_file(self):
        try:
            with open("equation_history.pkl", "rb") as f:
                self.history = pickle.load(f)
        except Exception:
            self.history = []

    def load_example(self, eq):
        self.equation_var.set(eq)
        self.show_message(f"Loaded example: {eq}")

    def show_message(self, msg, error=False):
        self.message_var.set(msg)
        if error:
            self.message_label.config(foreground="#d32f2f")
        else:
            self.message_label.config(foreground="#2e7d32")

    # Image functions
    def load_background_image(self, path=None):
        if not PIL_AVAILABLE:
            messagebox.showinfo("Pillow not found", "Pillow library required to load images. Install with:\n\npip install pillow")
            return
        if path is None:
            path = filedialog.askopenfilename(filetypes=[("Image files", "*.png;*.jpg;*.jpeg;*.bmp;*.gif")])
        if not path:
            return
        try:
            img = Image.open(path).convert("RGBA")
            # Resize to plot area size (approx) while keeping aspect
            img = img.resize((int(self.fig.bbox.bounds[2]), int(self.fig.bbox.bounds[3])), Image.LANCZOS)
            self.bg_image = img
            self.bg_image_path = path
            self.show_message(f"Loaded background image: {os.path.basename(path)}")
            # If a plot exists, redraw background
            self.apply_plot_style(dark=(self.theme_var.get()=="dark"))
            self._draw_background_image_on_axes()
            self.canvas.draw_idle()
        except Exception as e:
            self.show_message(f"Failed to load image: {e}", error=True)

    def load_thumbnail_image(self):
        if not PIL_AVAILABLE:
            messagebox.showinfo("Pillow not found", "Pillow library required to load images. Install with:\n\npip install pillow")
            return
        path = filedialog.askopenfilename(filetypes=[("Image files", "*.png;*.jpg;*.jpeg;*.bmp;*.gif")])
        if not path:
            return
        try:
            img = Image.open(path)
            img.thumbnail((200, 160))
            self.thumbnail = ImageTk.PhotoImage(img)
            self.show_thumbnail_popup(self.thumbnail, title="Thumbnail Preview")
            self.show_message(f"Loaded thumbnail: {os.path.basename(path)}")
        except Exception as e:
            self.show_message(f"Failed to load thumbnail: {e}", error=True)

    def show_thumbnail_popup(self, photoimage, title="Image"):
        top = tk.Toplevel(self.root)
        top.title(title)
        lbl = ttk.Label(top, image=photoimage)
        lbl.image = photoimage
        lbl.pack(padx=8, pady=8)

    def toggle_background(self):
        if self.bg_image is None and self.bg_image_path:
            # Attempt to load if path exists
            self.load_background_image(path=self.bg_image_path)
            return
        if self.bg_image is not None:
            # remove background
            self.bg_image = None
            self.bg_image_path = None
            self.apply_plot_style(dark=(self.theme_var.get()=="dark"))
            self.canvas.draw_idle()
            self.show_message("Background image removed")
        else:
            # no bg present - prompt to load one
            self.load_background_image()

    # Save plot to file
    def save_plot_image(self):
        fpath = filedialog.asksaveasfilename(defaultextension=".png", filetypes=[("PNG image", "*.png")])
        if not fpath:
            return
        try:
            # If background image exists, redraw with it for saving
            if self.bg_image is not None:
                self._draw_background_image_on_axes()
            self.fig.savefig(fpath, dpi=150, bbox_inches='tight')
            self.show_message(f"Saved plot to {fpath}")
        except Exception as e:
            self.show_message(f"Save failed: {e}", error=True)

    # Zoom and Pan handlers
    def on_scroll(self, event):
        base_scale = 1.1
        cur_xlim = self.ax.get_xlim()
        cur_ylim = self.ax.get_ylim()

        xdata = event.xdata
        ydata = event.ydata
        if xdata is None or ydata is None:
            return

        if event.button == 'up':
            scale_factor = 1 / base_scale
        elif event.button == 'down':
            scale_factor = base_scale
        else:
            scale_factor = 1

        new_width = (cur_xlim[1] - cur_xlim[0]) * scale_factor
        new_height = (cur_ylim[1] - cur_ylim[0]) * scale_factor

        relx = (cur_xlim[1] - xdata) / (cur_xlim[1] - cur_xlim[0])
        rely = (cur_ylim[1] - ydata) / (cur_ylim[1] - cur_ylim[0])

        self.ax.set_xlim([xdata - new_width * (1 - relx), xdata + new_width * relx])
        self.ax.set_ylim([ydata - new_height * (1 - rely), ydata + new_height * rely])
        self.canvas.draw_idle()

    def on_button_press(self, event):
        if event.button == 1 and event.inaxes:
            self._drag_start_x = event.x
            self._drag_start_y = event.y
            self._orig_xlim = self.ax.get_xlim()
            self._orig_ylim = self.ax.get_ylim()

    def on_button_release(self, event):
        self._drag_start_x = None
        self._drag_start_y = None

    def on_motion(self, event):
        if self._drag_start_x is None or self._drag_start_y is None or event.x is None or event.y is None or not event.inaxes:
            return

        dx = event.x - self._drag_start_x
        dy = event.y - self._drag_start_y

        dx_data = dx * (self._orig_xlim[1] - self._orig_xlim[0]) / self.canvas.get_tk_widget().winfo_width()
        dy_data = dy * (self._orig_ylim[1] - self._orig_ylim[0]) / self.canvas.get_tk_widget().winfo_height()

        self.ax.set_xlim(self._orig_xlim[0] - dx_data, self._orig_xlim[1] - dx_data)
        self.ax.set_ylim(self._orig_ylim[0] + dy_data, self._orig_ylim[1] + dy_data)

        self.canvas.draw_idle()


if __name__ == "__main__":
    root = tk.Tk()
    root.geometry("1200x780")
    app = EquationGrapherApp(root)
    root.mainloop()
