"""Reusable Tkinter widgets shared by Desktop tabs."""
import tkinter as tk
import tkinter.font as tkfont
import math
from tkinter import ttk


class RoundedPanel(tk.Frame):
    """A lightweight rounded surface drawn on a canvas, with a normal Tk content frame."""
    def __init__(self, parent, fill="#ffffff", parent_bg="#f4f1ec", outline="", radius=16, margin=5, **kwargs):
        super().__init__(parent, bg=parent_bg, bd=0, highlightthickness=0, **kwargs)
        self.fill, self.outline = fill, outline or fill
        self.radius, self.margin = radius, margin
        self.canvas = tk.Canvas(self, bg=parent_bg, bd=0, highlightthickness=0, width=420, height=90)
        self.canvas.pack(fill="both", expand=True)
        self.content = tk.Frame(self.canvas, bg=fill, bd=0, highlightthickness=0)
        self.window = self.canvas.create_window(margin, margin, anchor="nw", window=self.content)
        self.canvas.bind("<Configure>", self._resize)
        self.content.bind("<Configure>", lambda _event: self.after_idle(self._fit_content))

    def _fit_content(self):
        requested = self.content.winfo_reqheight() + self.margin * 2
        if requested > int(self.canvas.cget("height")):
            self.canvas.configure(height=requested)

    def _resize(self, event):
        width, height = max(1, event.width), max(1, event.height)
        margin = min(self.margin, max(1, min(width, height) // 4))
        self.canvas.coords(self.window, margin, margin)
        self.canvas.itemconfigure(self.window, width=max(1, width - margin * 2), height=max(1, height - margin * 2))
        radius = min(self.radius, width / 2, height / 2)
        points = []
        for cx, cy, start in ((width-radius, radius, -90), (width-radius, height-radius, 0), (radius, height-radius, 90), (radius, radius, 180)):
            for step in range(7):
                angle = (start + step * 90 / 6) * math.pi / 180
                points.extend((cx + radius * math.cos(angle), cy + radius * math.sin(angle)))
        self.canvas.delete("surface")
        self.canvas.create_polygon(points, smooth=True, splinesteps=12, fill=self.fill, outline=self.outline, tags="surface")
        self.canvas.tag_lower("surface")


class RoundedButton(tk.Canvas):
    """Small canvas button for genuinely rounded CTA controls in Tkinter."""
    def __init__(self, parent, text, command, primary=False, parent_bg="#ffffff", width=None, height=38):
        self.label, self.command, self.primary = text, command, primary
        self.parent_bg = parent_bg
        font = tkfont.Font(family="Segoe UI", size=9, weight="bold" if primary else "normal")
        width = width or max(86, font.measure(text) + 28)
        self.height = height
        super().__init__(parent, width=width, height=height, bg=parent_bg, bd=0, highlightthickness=0, takefocus=True, cursor="hand2")
        self.font = font
        self.bind("<Configure>", lambda _event: self._draw())
        self.bind("<Enter>", self._enter)
        self.bind("<Leave>", self._leave)
        self.bind("<Button-1>", lambda _event: self.command())
        self.bind("<Return>", lambda _event: self.command())
        self.bind("<space>", lambda _event: self.command())
        self._draw()

    def set_text(self, text):
        self.label = text
        self.configure(width=max(86, self.font.measure(text) + 28))
        self._draw()

    def _draw(self, hover=False):
        self.delete("all")
        w, h = max(2, self.winfo_width()), max(2, self.winfo_height())
        fill = ("#bf3c27" if hover else "#d94b32") if self.primary else ("#eee7df" if hover else "#f5f1eb")
        fg = "#ffffff" if self.primary else "#3d3731"
        r = 12
        self.create_polygon(r, 1, w-r, 1, w-1, r, w-1, h-r, w-r, h-1, r, h-1, 1, h-r, 1, r, smooth=True, splinesteps=16, fill=fill, outline=fill)
        self.create_text(w / 2, h / 2, text=self.label, font=self.font, fill=fg)

    def _enter(self, _event):
        self._draw(hover=True)

    def _leave(self, _event):
        self._draw()


def create_table(parent, columns):
    frame = ttk.Frame(parent)
    frame.pack(fill="both", expand=True)
    keys = [column[0] for column in columns]
    tree = ttk.Treeview(frame, columns=keys, show="headings", selectmode="browse")
    for key, label, width in columns:
        tree.heading(key, text=label)
        tree.column(key, width=width, anchor="w" if key == "name" else "center", stretch=(key == "name"))
    scroll = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=scroll.set)
    tree.pack(side="left", fill="both", expand=True)
    scroll.pack(side="right", fill="y")
    return tree
