"""
Voice Cloner - Self-host Windows Application
Entrypoint
"""
import customtkinter as ctk
import logging
from pathlib import Path
from datetime import datetime

# Setup logging
log_dir = Path("logs")
log_dir.mkdir(exist_ok=True)
log_file = log_dir / f"app_{datetime.now().strftime('%Y%m%d')}.txt"

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_file, encoding='utf-8'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

# Set appearance
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


def main():
    """Main entry point."""
    try:
        from ui.main_window import MainApp
        
        logger.info("Starting Voice Cloner application...")
        app = MainApp()
        app.mainloop()
        
    except Exception as e:
        logger.exception("Fatal error:")
        import tkinter.messagebox as mb
        mb.showerror("Fatal Error", f"Ứng dụng gặp lỗi nghiêm trọng:\n{e}")


if __name__ == "__main__":
    main()
