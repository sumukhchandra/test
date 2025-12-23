import tkinter as tk
from tkinter import ttk
import threading
import sys
import os

# --- Visual Assets ---
# Simple "Brain" and "Mic" representation using emojis or text since we lack image assets
ICON_BRAIN = "🧠"
ICON_MIC = "🎤"

class FloatingAtomTk:
    def __init__(self, on_submit=None, on_mic=None, wake_service=None):
        self.root = tk.Tk()
        self.on_submit = on_submit
        self.on_mic = on_mic
        self.wake_service = wake_service
        self.expanded = False
        
        # --- Window Setup ---
        self.root.overrideredirect(True) # Frameless
        self.root.wm_attributes("-topmost", True) # Always on top
        # Windows Transparent Color Key (makes this specific color transparent)
        self.transparent_color = "#000001" 
        self.root.wm_attributes("-transparentcolor", self.transparent_color)
        self.root.config(bg=self.transparent_color)
        
        self.width = 60
        self.height = 60
        screen_width = self.root.winfo_screenwidth()
        self.x = screen_width - 100
        self.y = 100
        self.root.geometry(f"{self.width}x{self.height}+{self.x}+{self.y}")
        
        # --- Main Container (The Bubble) ---
        # We use a Canvas for custom shapes (Circle)
        self.canvas = tk.Canvas(self.root, width=60, height=60, bg=self.transparent_color, highlightthickness=0)
        self.canvas.pack()
        
        # Draw Circle
        self.bubble_color = "#3090FF"
        self.circle_id = self.canvas.create_oval(2, 2, 58, 58, fill=self.bubble_color, outline="")
        
        # Draw Icon
        # Default to Mic if Wake Service is active (Always On)
        initial_icon = ICON_MIC if self.wake_service else ICON_BRAIN
        self.text_id = self.canvas.create_text(30, 30, text=initial_icon, font=("Segoe UI Emoji", 24), fill="white")
        
        # --- Expanded UI (Hidden by default) ---
        # Since Tkinter transparency is window-based, creating a complex expanded UI 
        # inside the SAME transparent window is hard. 
        # Strategy: Use a Toplevel for the expanded menu OR just resize this window and fill it with a Frame.
        
        self.main_frame = tk.Frame(self.root, bg="#1e1e1e") # Dark background
        
        # --- Header / Drag Grip ---
        self.header = tk.Frame(self.main_frame, bg="#2d2d2d", height=25)
        self.header.pack(fill=tk.X, side=tk.TOP)
        
        # Add a label to the header
        self.header_label = tk.Label(self.header, text="Atom AI", bg="#2d2d2d", fg="#aaaaaa", font=("Arial", 8))
        self.header_label.pack(side=tk.LEFT, padx=10)
        
        # Bind Drag Events to Header and Label
        self.header.bind("<Button-1>", self.on_click)
        self.header.bind("<B1-Motion>", self.on_drag)
        self.header_label.bind("<Button-1>", self.on_click)
        self.header_label.bind("<B1-Motion>", self.on_drag)

        # Chat History
        self.history = tk.Text(self.main_frame, bg="#1e1e1e", fg="#e0e0e0", font=("Arial", 10), height=10, width=30, bd=0)
        self.history.pack(padx=5, pady=5, fill=tk.BOTH, expand=True)
        self.history.config(state=tk.DISABLED)
        
        # Input Area
        input_frame = tk.Frame(self.main_frame, bg="#1e1e1e")
        input_frame.pack(fill=tk.X, padx=5, pady=5)
        
        self.entry = tk.Entry(input_frame, bg="#2d2d2d", fg="white", font=("Arial", 11), bd=0)
        self.entry.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=5)
        self.entry.bind("<Return>", self.handle_return)
        
        send_btn = tk.Button(input_frame, text="➤", command=self.handle_submit, bg="#3090FF", fg="white", bd=0, font=("Arial", 10, "bold"))
        send_btn.pack(side=tk.RIGHT, padx=(5, 0))

        # Mic Button
        self.mic_btn = tk.Button(input_frame, text="🎤", command=self.handle_mic, bg="#3090FF", fg="white", bd=0, font=("Arial", 10, "bold"))
        self.mic_btn.pack(side=tk.RIGHT, padx=(5, 0))

        # --- Events ---
        self.canvas.bind("<Button-1>", self.on_click)
        self.canvas.bind("<B1-Motion>", self.on_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_release)
        
        self.is_dragging = False
        self.start_x = 0
        self.start_y = 0

        # Wake Signal polling
        if self.wake_service:
            # Wake service usually runs in a thread. We need a way to callback safely.
            # We can't pass 'self.handle_mic' directly to a thread if it touches GUI.
            # But in Tkinter, simple callbacks might work if thread-safe, otherwise use `after`.
            # For this MVP, direct call usually works if simple.
            self.wake_service.on_wake = self.trigger_mic_from_wake

    def on_click(self, event):
        # Store initial mouse position relative to the widget (window)
        self.start_x = event.x
        self.start_y = event.y
        self.is_dragging = False

    def on_drag(self, event):
        self.is_dragging = True
        # Calculate delta from initial click position
        dx = event.x - self.start_x
        dy = event.y - self.start_y
        
        # Move window by delta
        new_x = self.root.winfo_x() + dx
        new_y = self.root.winfo_y() + dy
        
        self.x = new_x
        self.y = new_y
        self.root.geometry(f"+{new_x}+{new_y}")

    def on_release(self, event):
        if not self.is_dragging:
            self.toggle_expand()

    def toggle_expand(self):
        if self.expanded:
            # Collapse
            self.main_frame.pack_forget()
            self.canvas.pack()
            self.root.geometry(f"{60}x{60}+{self.x}+{self.y}")
            # Restore round shape visual by setting bg back to transparent logic
            # (Tkinter makes this tricky, frame hides canvas).
            # Simplified: Just hide the frame.
            self.expanded = False
        else:
            # Expand
            # Resize window
            self.root.geometry(f"300x400+{self.x}+{self.y}")
            self.canvas.pack_forget() # Hide bubble
            self.main_frame.pack(fill=tk.BOTH, expand=True) # Show Full UI
            self.entry.focus_set()
            self.expanded = True

    def handle_return(self, event):
        self.handle_submit()

    def handle_submit(self):
        text = self.entry.get().strip()
        if not text: return
        
        self.entry.delete(0, tk.END)
        self.add_message("You", text)
        
        # Collapse back to bubble to show "working" state? Optional.
        # self.toggle_expand() 
        
        if self.on_submit:
            # Run in thread to not freeze UI
            threading.Thread(target=self.run_submit, args=(text,)).start()

    def run_submit(self, text):
        response = self.on_submit(text)
        # Schedule GUI update
        self.root.after(0, lambda: self.add_message("Atom", response))

    def trigger_mic_from_wake(self):
        self.root.after(0, self.handle_mic)

    def handle_mic(self):
        # Visual indication
        self.canvas.itemconfig(self.circle_id, fill="#FF4757") # Red
        if self.on_mic:
            # We pass a simple interface adapter
            self.on_mic(self)
            
    def set_listening(self, listening):
        # Called by main loop
        color = "#FF4757" if listening else "#3090FF"
        # Update canvas color safely
        self.root.after(0, lambda: self.canvas.itemconfig(self.circle_id, fill=color))
        
        # Update Mic Button if it exists (Expanded Mode)
        if hasattr(self, 'mic_btn'):
            self.root.after(0, lambda: self.mic_btn.config(bg=color))
        
    def add_message(self, sender, text):
        self.history.config(state=tk.NORMAL)
        self.history.insert(tk.END, f"{sender}: {text}\n\n")
        self.history.see(tk.END)
        self.history.config(state=tk.DISABLED)

    def run(self):
        self.root.mainloop()

def start_ui(on_submit_callback=None, on_mic_callback=None, wake_service=None):
    app = FloatingAtomTk(on_submit=on_submit_callback, on_mic=on_mic_callback, wake_service=wake_service)
    app.run()

if __name__ == "__main__":
    start_ui()
