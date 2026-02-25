import os
import subprocess
import sys
import threading
from threading import Timer
import webbrowser
import tkinter as tk
from tkinter import messagebox, simpledialog, scrolledtext

class AppController:
    def __init__(self, root):
        self.root = root
        self.root.title("Discord Archive Control Center")
        self.root.geometry("600x500")
        self.root.configure(bg="#313338")
        self.processes = [] # List to track running subprocesses

        # --- UI LAYOUT ---
        # Header
        self.label = tk.Label(root, text="Discord Archive Tool", font=("Helvetica", 16, "bold"), 
                             fg="white", bg="#313338", pady=10)
        self.label.pack()

        # Button Container
        btn_frame = tk.Frame(root, bg="#313338")
        btn_frame.pack(pady=10)

        self.token_btn = tk.Button(btn_frame, text="Set Bot Token", command=self.set_token, 
                                  width=15, bg="#5865f2", fg="white")
        self.token_btn.grid(row=0, column=0, padx=5)

        self.bot_btn = tk.Button(btn_frame, text="Start Bot", command=lambda: self.start_process("BackUpBOT.py"), 
                                width=15, bg="#43b581", fg="white")
        self.bot_btn.grid(row=0, column=1, padx=5)

        self.web_btn = tk.Button(btn_frame, text="Start Dashboard", command=lambda: self.start_interface("app.py"), 
                                width=15, bg="#faa61a", fg="white")
        self.web_btn.grid(row=0, column=2, padx=5)

        # Console Log Window
        tk.Label(root, text="System Logs:", fg="white", bg="#313338").pack(anchor="w", padx=20)
        self.log_widget = scrolledtext.ScrolledText(root, height=15, bg="#1e1f22", fg="#dcddde", 
                                                   font=("Consolas", 9), insertbackground="white")
        self.log_widget.pack(padx=20, pady=5, fill=tk.BOTH, expand=True)
        
        # This tells Tkinter: "When the window is closed, run self.on_closing"
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        self.setup_environment()

    def log(self, message):
        """Thread-safe logging to the text widget."""
        self.log_widget.insert(tk.END, message + "\n")
        self.log_widget.see(tk.END) # Auto-scroll to bottom

    def setup_environment(self):
        self.log(">>> Checking environment...")
        if not os.path.exists("venv"):
            self.log(">>> Creating Virtual Environment (one-time setup)...")
            subprocess.run([sys.executable, "-m", "venv", "venv"])
        
        pip_path = os.path.join("venv", "Scripts", "pip") if os.name == "nt" else os.path.join("venv", "bin", "pip")
        self.log(">>> Syncing dependencies...")
        subprocess.run([pip_path, "install", "discord.py", "flask", "python-dotenv"])
        self.log(">>> System Ready.")

    def set_token(self):
        token = simpledialog.askstring("Bot Token", "Enter Discord Bot Token:", show='*')
        if token:
            with open(".env", "w") as f:
                f.write(f"DISCORD_TOKEN={token}")
            self.log(">>> Token updated successfully.")

    def start_process(self, script_name):
        """Starts a script and redirects its output to the log window."""
        python_exe = os.path.join("venv", "Scripts", "python") if os.name == "nt" else os.path.join("venv", "bin", "python")
        
        def run():
            process = subprocess.Popen(
                [python_exe, "-u", script_name],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1
            )
            self.processes.append(process) # Keep track of the process
            self.log(f">>> Started {script_name} (PID: {process.pid})")
            
            # Read output line by line as it happens
            for line in process.stdout:
                self.root.after(0, self.log, line.strip())

        # Run in a background thread so the GUI doesn't freeze
        threading.Thread(target=run, daemon=True).start()
    
    def start_interface(self, script_name):
        """Starts the web interface and opens it in the default browser."""
        self.start_process(script_name)
        # Delay opening the browser to give the server time to start
        Timer(3, lambda: webbrowser.open("http://localhost:5000")).start()

    def on_closing(self):
        """Terminate all running subprocesses before closing the GUI."""
        for process in self.processes:
            process.terminate()
        self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = AppController(root)
    root.mainloop()