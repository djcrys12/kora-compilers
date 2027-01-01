"""Plantilla de programa Windows de KORA. Lee config.json junto al ejecutable (o embebido)."""
import json, os, sys, tkinter as tk
from tkinter import ttk

def load_config():
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    for p in [os.path.join(base, "config.json"), os.path.join(os.getcwd(), "config.json")]:
        if os.path.exists(p):
            return json.load(open(p, encoding="utf-8"))
    return {"title": "Programa KORA", "spec": "Creado por KORA, tu agente de IA."}

cfg = load_config()
root = tk.Tk(); root.title(cfg.get("title", "KORA")); root.geometry("720x480")
ttk.Label(root, text=cfg.get("title", "KORA"), font=("Segoe UI", 20, "bold")).pack(pady=16)
txt = tk.Text(root, wrap="word", font=("Segoe UI", 11)); txt.pack(fill="both", expand=True, padx=16, pady=8)
txt.insert("1.0", cfg.get("spec", "")); txt.config(state="disabled")
ttk.Label(root, text="Hecha y diseñada en Puebla por DJ Crys").pack(pady=10)
root.mainloop()
