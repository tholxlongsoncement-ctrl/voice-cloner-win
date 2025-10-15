"""Reusable UI components."""
import customtkinter as ctk
from tkinter import filedialog
from typing import Callable, Optional


class PathPicker(ctk.CTkFrame):
    """Component chọn file/folder với entry + button."""
    
    def __init__(
        self, 
        master, 
        label_text: str = "File:", 
        button_text: str = "Browse...",
        file_types: Optional[list] = None,
        mode: str = "file",  # "file" hoặc "folder"
        **kwargs
    ):
        super().__init__(master, **kwargs)
        
        self.mode = mode
        self.file_types = file_types or [("All files", "*.*")]
        
        # Label
        self.label = ctk.CTkLabel(self, text=label_text, width=80, anchor="w")
        self.label.grid(row=0, column=0, padx=5, pady=5, sticky="w")
        
        # Entry
        self.entry = ctk.CTkEntry(self, width=300)
        self.entry.grid(row=0, column=1, padx=5, pady=5, sticky="ew")
        
        # Button
        self.button = ctk.CTkButton(
            self, 
            text=button_text, 
            width=100,
            command=self._browse
        )
        self.button.grid(row=0, column=2, padx=5, pady=5)
        
        self.grid_columnconfigure(1, weight=1)
    
    def _browse(self):
        """Mở dialog chọn file/folder."""
        if self.mode == "file":
            path = filedialog.askopenfilename(filetypes=self.file_types)
        else:
            path = filedialog.askdirectory()
        
        if path:
            self.entry.delete(0, "end")
            self.entry.insert(0, path)
    
    def get(self) -> str:
        """Lấy đường dẫn hiện tại."""
        return self.entry.get()
    
    def set(self, value: str) -> None:
        """Set đường dẫn."""
        self.entry.delete(0, "end")
        self.entry.insert(0, value)


class LogConsole(ctk.CTkTextbox):
    """Console log read-only."""
    
    def __init__(self, master, **kwargs):
        kwargs.setdefault("height", 150)
        kwargs.setdefault("state", "disabled")
        super().__init__(master, **kwargs)
    
    def log(self, message: str) -> None:
        """Thêm message vào console."""
        self.configure(state="normal")
        self.insert("end", message + "\n")
        self.see("end")
        self.configure(state="disabled")
    
    def clear(self) -> None:
        """Xóa console."""
        self.configure(state="normal")
        self.delete("1.0", "end")
        self.configure(state="disabled")


class ProgressFrame(ctk.CTkFrame):
    """Frame chứa progress bar + log console."""
    
    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)
        
        # Progress bar
        self.progress = ctk.CTkProgressBar(self, width=400)
        self.progress.grid(row=0, column=0, padx=10, pady=10, sticky="ew")
        self.progress.set(0)
        
        # Log console
        self.console = LogConsole(self, width=500)
        self.console.grid(row=1, column=0, padx=10, pady=10, sticky="nsew")
        
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
    
    def set_progress(self, value: float) -> None:
        """Set giá trị progress (0.0 - 1.0)."""
        self.progress.set(value)
    
    def log(self, message: str) -> None:
        """Log message."""
        self.console.log(message)
    
    def clear_log(self) -> None:
        """Xóa log."""
        self.console.clear()
