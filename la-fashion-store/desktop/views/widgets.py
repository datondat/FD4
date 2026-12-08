"""Reusable Tkinter widgets shared by Desktop tabs."""
from tkinter import ttk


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
