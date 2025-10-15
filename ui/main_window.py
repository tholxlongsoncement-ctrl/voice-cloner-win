"""Main application window - UPDATED for Coqui TTS."""
import customtkinter as ctk
from tkinter import messagebox
import threading
import queue
from pathlib import Path
from datetime import datetime
import os
import yaml
from typing import Optional
import torch

from core.device import get_device, device_label, get_device_info
from core.audio import validate_audio_file, get_audio_duration
from core.tts_engine import TTSEngine
from core.recorder import list_input_devices, record, save_wav
from ui.components import PathPicker, ProgressFrame


class SettingsWindow(ctk.CTkToplevel):
    """Cửa sổ Settings với model selector."""
    
    def __init__(self, parent, config, callback):
        super().__init__(parent)
        
        self.config = config
        self.callback = callback
        
        self.title("⚙️ Settings")
        self.geometry("600x500")
        self.grab_set()  # Modal
        
        # Model selection
        model_frame = ctk.CTkFrame(self)
        model_frame.pack(fill="x", padx=20, pady=10)
        
        ctk.CTkLabel(
            model_frame, 
            text="Model:",
            font=("Arial", 12, "bold")
        ).grid(row=0, column=0, sticky="w", padx=5, pady=5)
        
        models = TTSEngine.list_available_models()
        model_names = [f"{k.split('/')[-1]} - {v['name']}" for k, v in models.items()]
        model_keys = list(models.keys())
        
        current_idx = 0
        if config.get('model_name') in model_keys:
            current_idx = model_keys.index(config.get('model_name'))
        
        self.model_combo = ctk.CTkComboBox(
            model_frame,
            values=model_names,
            width=400,
            state="readonly"
        )
        self.model_combo.grid(row=0, column=1, padx=5, pady=5)
        self.model_combo.set(model_names[current_idx])
        
        self.model_keys = model_keys
        
        # Sample rate
        sr_frame = ctk.CTkFrame(self)
        sr_frame.pack(fill="x", padx=20, pady=10)
        
        ctk.CTkLabel(
            sr_frame,
            text="Sample Rate:",
            font=("Arial", 12, "bold")
        ).grid(row=0, column=0, sticky="w", padx=5, pady=5)
        
        self.sr_combo = ctk.CTkComboBox(
            sr_frame,
            values=["22050", "24000", "48000"],
            width=150,
            state="readonly"
        )
        self.sr_combo.grid(row=0, column=1, padx=5, pady=5)
        self.sr_combo.set(str(config.get('sample_rate', 24000)))
        
        # Output directory
        output_frame = ctk.CTkFrame(self)
        output_frame.pack(fill="x", padx=20, pady=10)
        
        self.output_picker = PathPicker(
            output_frame,
            label_text="Output Dir:",
            button_text="Browse",
            mode="folder"
        )
        self.output_picker.pack(fill="x", padx=5, pady=5)
        self.output_picker.set(config.get('output_dir', './outputs'))
        
        # Options
        options_frame = ctk.CTkFrame(self)
        options_frame.pack(fill="x", padx=20, pady=10)
        
        self.normalize_var = ctk.BooleanVar(value=config.get('normalize_audio', True))
        ctk.CTkCheckBox(
            options_frame,
            text="Normalize audio",
            variable=self.normalize_var
        ).pack(anchor="w", padx=10, pady=5)
        
        self.verbose_var = ctk.BooleanVar(value=config.get('verbose_logging', False))
        ctk.CTkCheckBox(
            options_frame,
            text="Verbose logging",
            variable=self.verbose_var
        ).pack(anchor="w", padx=10, pady=5)
        
        self.auto_resample_var = ctk.BooleanVar(value=config.get('auto_resample', True))
        ctk.CTkCheckBox(
            options_frame,
            text="Auto resample input",
            variable=self.auto_resample_var
        ).pack(anchor="w", padx=10, pady=5)
        
        # Buttons
        btn_frame = ctk.CTkFrame(self)
        btn_frame.pack(pady=20)
        
        ctk.CTkButton(
            btn_frame,
            text="💾 Save",
            width=120,
            command=self._save
        ).pack(side="left", padx=10)
        
        ctk.CTkButton(
            btn_frame,
            text="Cancel",
            width=120,
            command=self.destroy
        ).pack(side="left", padx=10)
    
    def _save(self):
        """Lưu settings."""
        idx = self.model_combo.current() if hasattr(self.model_combo, 'current') else 0
        
        new_config = {
            'model_name': self.model_keys[idx],
            'sample_rate': int(self.sr_combo.get()),
            'output_dir': self.output_picker.get(),
            'normalize_audio': self.normalize_var.get(),
            'verbose_logging': self.verbose_var.get(),
            'auto_resample': self.auto_resample_var.get()
        }
        
        self.callback(new_config)
        messagebox.showinfo("Success", "Settings saved! Vui lòng restart app để áp dụng model mới.")
        self.destroy()


class MainApp(ctk.CTk):
    """Main application window - UPDATED VERSION."""
    
    def __init__(self):
        super().__init__()
        
        # Window setup
        self.title("Voice Cloner (Self-host) - Coqui TTS")
        self.geometry("850x950")
        
        # Load config
        self.config = self._load_config()
        
        # Device detection
        self.device = get_device()
        self.device_info = get_device_info()
        
        # TTS Engine (khởi tạo lazy)
        self.tts_engine: Optional[TTSEngine] = None
        
        # Threading
        self.task_queue = queue.Queue()
        self.is_processing = False
        
        # Stats
        self.total_files_created = 0
        self.total_time_spent = 0.0
        
        # Build UI
        self._build_ui()
        
        # Start queue checker
        self.after(100, self._check_queue)
    
    def _load_config(self) -> dict:
        """Load config từ YAML."""
        config_path = Path("configs/app_config.yaml")
        if config_path.exists():
            with open(config_path, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f)
        
        # Default config
        return {
            'model_name': 'tts_models/multilingual/multi-dataset/xtts_v2',
            'sample_rate': 24000,
            'output_dir': './outputs',
            'voice_cache_dir': './voice_cache',
            'log_dir': './logs',
            'normalize_audio': True,
            'auto_resample': True,
            'verbose_logging': False,
            'max_text_length': 500,
            'record_sample_rate': 22050,
            'record_duration': 10
        }
    
    def _save_config(self, new_config: dict) -> None:
        """Lưu config mới."""
        self.config.update(new_config)
        
        config_path = Path("configs/app_config.yaml")
        config_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(config_path, 'w', encoding='utf-8') as f:
            yaml.dump(self.config, f, allow_unicode=True)
    
    def _build_ui(self):
        """Xây dựng giao diện."""
        
        # === HEADER ===
        header_frame = ctk.CTkFrame(self)
        header_frame.pack(fill="x", padx=10, pady=10)
        
        title_label = ctk.CTkLabel(
            header_frame, 
            text="🎙️ Voice Cloner (Coqui TTS)",
            font=("Arial", 20, "bold")
        )
        title_label.pack(side="left", padx=10)
        
        device_text, device_color = device_label(self.device)
        self.device_label = ctk.CTkLabel(
            header_frame,
            text=device_text,
            text_color=device_color,
            font=("Arial", 12, "bold")
        )
        self.device_label.pack(side="left", padx=20)
        
        # GPU info
        if self.device == "cuda":
            gpu_mem = self.device_info.get('gpu_memory', 0)
            gpu_mem_gb = gpu_mem if gpu_mem < 100 else gpu_mem / 1024**3  # Convert if in bytes
            mem_label = ctk.CTkLabel(
                header_frame,
                text=f"VRAM: {gpu_mem_gb:.1f}GB",
                font=("Arial", 10),
                text_color="gray"
            )
            mem_label.pack(side="left", padx=5)
        
        settings_btn = ctk.CTkButton(
            header_frame,
            text="⚙️ Settings",
            width=100,
            command=self._open_settings
        )
        settings_btn.pack(side="right", padx=10)
        
        # === MODEL INFO BANNER ===
        info_frame = ctk.CTkFrame(self, fg_color="#2B2B2B")
        info_frame.pack(fill="x", padx=10, pady=5)
        
        model_name_short = self.config.get('model_name', '').split('/')[-1].upper()
        self.model_info_label = ctk.CTkLabel(
            info_frame,
            text=f"Model: {model_name_short} | Supports Voice Cloning ✓ | Cache: %LOCALAPPDATA%\\tts",
            font=("Arial", 10),
            text_color="#4CAF50"
        )
        self.model_info_label.pack(pady=5)
        
        # === SPEAKER FRAME ===
        speaker_frame = ctk.CTkFrame(self)
        speaker_frame.pack(fill="x", padx=10, pady=10)
        
        speaker_title = ctk.CTkLabel(
            speaker_frame,
            text="Giọng mẫu (Speaker Reference)",
            font=("Arial", 14, "bold")
        )
        speaker_title.pack(anchor="w", padx=10, pady=5)
        
        self.speaker_picker = PathPicker(
            speaker_frame,
            label_text="File WAV:",
            file_types=[("WAV files", "*.wav"), ("All files", "*.*")]
        )
        self.speaker_picker.pack(fill="x", padx=10, pady=5)
        
        record_btn = ctk.CTkButton(
            speaker_frame,
            text="🎤 Ghi mẫu",
            width=120,
            command=self._open_recorder
        )
        record_btn.pack(anchor="w", padx=10, pady=5)
        
        self.speaker_info_label = ctk.CTkLabel(
            speaker_frame,
            text="Chưa chọn file (cần ≥3s)",
            text_color="gray"
        )
        self.speaker_info_label.pack(anchor="w", padx=10, pady=5)
        
        self.consent_var = ctk.BooleanVar(value=False)
        self.consent_check = ctk.CTkCheckBox(
            speaker_frame,
            text="✓ Tôi xác nhận có quyền sử dụng giọng này (consent)",
            variable=self.consent_var,
            font=("Arial", 12, "bold"),
            text_color="#FF5722"
        )
        self.consent_check.pack(anchor="w", padx=10, pady=10)
        
        # Bind speaker file change
        self.speaker_picker.entry.bind("<FocusOut>", self._validate_speaker)
        self.speaker_picker.button.configure(command=lambda: [self.speaker_picker._browse(), self._validate_speaker()])
        
        # === TEXT FRAME ===
        text_frame = ctk.CTkFrame(self)
        text_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        text_title = ctk.CTkLabel(
            text_frame,
            text="Nội dung (Text to Speech)",
            font=("Arial", 14, "bold")
        )
        text_title.pack(anchor="w", padx=10, pady=5)
        
        self.text_input = ctk.CTkTextbox(text_frame, height=150)
        self.text_input.pack(fill="both", expand=True, padx=10, pady=5)
        self.text_input.insert("1.0", "Xin chào, đây là giọng nhân bản của tôi bằng Coqui TTS.")
        
        batch_frame = ctk.CTkFrame(text_frame, fg_color="transparent")
        batch_frame.pack(fill="x", padx=10, pady=5)
        
        self.batch_var = ctk.BooleanVar(value=False)
        batch_check = ctk.CTkCheckBox(
            batch_frame,
            text="Batch mode (mỗi dòng = 1 file)",
            variable=self.batch_var
        )
        batch_check.pack(side="left")
        
        # Cảnh báo CPU batch
        if self.device == "cpu":
            cpu_warning = ctk.CTkLabel(
                batch_frame,
                text="⚠ CPU mode: khuyến nghị batch ≤3 dòng",
                text_color="#FF9800",
                font=("Arial", 10)
            )
            cpu_warning.pack(side="left", padx=20)
        
        # === CONTROL FRAME ===
        control_frame = ctk.CTkFrame(self)
        control_frame.pack(fill="x", padx=10, pady=10)
        
        self.generate_btn = ctk.CTkButton(
            control_frame,
            text="🚀 Generate (Tạo giọng)",
            height=40,
            font=("Arial", 14, "bold"),
            command=self._start_generation
        )
        self.generate_btn.pack(pady=10)
        
        self.open_output_btn = ctk.CTkButton(
            control_frame,
            text="📁 Mở thư mục đầu ra",
            command=self._open_output_folder,
            state="disabled"
        )
        self.open_output_btn.pack(pady=5)
        
        # === PROGRESS FRAME ===
        self.progress_frame = ProgressFrame(self)
        self.progress_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        # === FOOTER ===
        footer_frame = ctk.CTkFrame(self)
        footer_frame.pack(fill="x", padx=10, pady=10)
        
        self.status_label = ctk.CTkLabel(
            footer_frame,
            text=f"Model: {self.config.get('model_name', 'N/A').split('/')[-1]} | SR: {self.config.get('sample_rate', 24000)}Hz | Files: 0 | Time: 0.0s",
            font=("Arial", 10)
        )
        self.status_label.pack()
    
    def _validate_speaker(self, event=None):
        """Kiểm tra file speaker hợp lệ."""
        path = self.speaker_picker.get()
        if not path:
            self.speaker_info_label.configure(text="Chưa chọn file (cần ≥3s)", text_color="gray")
            return
        
        is_valid, message = validate_audio_file(path, min_duration=3.0)
        if is_valid:
            duration = get_audio_duration(path)
            self.speaker_info_label.configure(
                text=f"✓ {message}",
                text_color="green"
            )
        else:
            self.speaker_info_label.configure(
                text=f"✗ {message}",
                text_color="red"
            )
    
    def _open_settings(self):
        """Mở dialog settings."""
        SettingsWindow(self, self.config, self._save_config)
    
    def _open_recorder(self):
        """Mở dialog ghi âm."""
        RecorderWindow(self, self.speaker_picker, self.config, self._validate_speaker)
    
    def _start_generation(self):
        """Bắt đầu quá trình generation."""
        if self.is_processing:
            messagebox.showwarning("Cảnh báo", "Đang xử lý, vui lòng đợi!")
            return
        
        # Validate
        if not self.consent_var.get():
            messagebox.showerror(
                "Lỗi Consent",
                "Bạn phải tick vào checkbox consent để xác nhận quyền sử dụng giọng!\n\n⚠ Voice cloning chỉ nên dùng với giọng của chính bạn hoặc có sự đồng ý rõ ràng."
            )
            return
        
        speaker_path = self.speaker_picker.get()
        if not speaker_path:
            messagebox.showerror("Lỗi", "Vui lòng chọn file giọng mẫu!")
            return
        
        is_valid, msg = validate_audio_file(speaker_path, min_duration=3.0)
        if not is_valid:
            messagebox.showerror("Lỗi", f"File giọng mẫu không hợp lệ:\n{msg}")
            return
        
        text = self.text_input.get("1.0", "end-1c").strip()
        if not text:
            messagebox.showerror("Lỗi", "Vui lòng nhập text!")
            return
        
        # CPU batch warning
        if self.device == "cpu" and self.batch_var.get():
            lines = [l.strip() for l in text.split('\n') if l.strip()]
            if len(lines) > 3:
                result = messagebox.askyesno(
                    "Cảnh báo CPU",
                    f"Bạn đang dùng CPU và batch {len(lines)} dòng.\n"
                    f"Thời gian ước tính: {len(lines) * 25}s - {len(lines) * 40}s.\n\n"
                    f"Tiếp tục?"
                )
                if not result:
                    return
        
        # Start processing
        self.is_processing = True
        self.generate_btn.configure(state="disabled", text="⏳ Đang xử lý...")
        self.progress_frame.clear_log()
        self.progress_frame.set_progress(0)
        
        # Run in thread
        thread = threading.Thread(
            target=self._generation_worker,
            args=(speaker_path, text),
            daemon=True
        )
        thread.start()
    
    def _generation_worker(self, speaker_path: str, text: str):
        """Worker thread cho generation."""
        try:
            # Load engine nếu chưa
            if self.tts_engine is None:
                self.task_queue.put(("log", "═══════════════════════════════"))
                self.task_queue.put(("log", "Đang load Coqui TTS model..."))
                self.task_queue.put(("log", f"Model: {self.config.get('model_name')}"))
                self.task_queue.put(("log", f"Device: {self.device}"))
                self.task_queue.put(("log", "═══════════════════════════════"))
                
                self.tts_engine = TTSEngine(
                    model_name=self.config.get('model_name', 'tts_models/multilingual/multi-dataset/xtts_v2'),
                    device=self.device,
                    sample_rate=self.config.get('sample_rate', 24000),
                    normalize=self.config.get('normalize_audio', True),
                    auto_resample=self.config.get('auto_resample', True),
                    verbose=self.config.get('verbose_logging', False)
                )
                self.tts_engine.load_model()
                self.task_queue.put(("log", "✓ Model loaded & cached!"))
                self.task_queue.put(("log", ""))
            
            output_dir = Path(self.config.get('output_dir', './outputs'))
            output_dir.mkdir(parents=True, exist_ok=True)
            
            # Batch hoặc single
            if self.batch_var.get():
                lines = [l.strip() for l in text.split('\n') if l.strip()]
                self.task_queue.put(("log", f"📋 Batch mode: {len(lines)} dòng"))
                self.task_queue.put(("log", ""))
                
                files_created = 0
                total_time = 0.0
                
                for i, line in enumerate(lines, 1):
                    self.task_queue.put(("progress", i / len(lines)))
                    self.task_queue.put(("log", f"[{i}/{len(lines)}] {line[:60]}..."))
                    
                    out_path = output_dir / f"line_{i:03d}.wav"
                    process_time = self.tts_engine.synth_one(
                        line, speaker_path, str(out_path), language="vi"
                    )
                    
                    files_created += 1
                    total_time += process_time
                    
                    self.task_queue.put(("log", f"   ⏱ {process_time:.2f}s"))
                    self.task_queue.put(("log", ""))
                
                avg_time = total_time / len(lines) if len(lines) > 0 else 0
                self.task_queue.put(("log", "═══════════════════════════════"))
                self.task_queue.put(("log", f"✓ Hoàn tất {files_created} file!"))
                self.task_queue.put(("log", f"⏱ Tổng thời gian: {total_time:.2f}s"))
                self.task_queue.put(("log", f"⏱ Trung bình: {avg_time:.2f}s/file"))
                self.task_queue.put(("stats", (files_created, total_time)))
            
            else:
                self.task_queue.put(("log", "📝 Single mode"))
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                out_path = output_dir / f"cloned_{timestamp}.wav"
                
                self.task_queue.put(("progress", 0.5))
                process_time = self.tts_engine.synth_one(
                    text, speaker_path, str(out_path), language="vi"
                )
                
                self.task_queue.put(("progress", 1.0))
                self.task_queue.put(("log", "═══════════════════════════════"))
                self.task_queue.put(("log", f"✓ Đã lưu: {out_path.name}"))
                self.task_queue.put(("log", f"⏱ Thời gian: {process_time:.2f}s"))
                self.task_queue.put(("stats", (1, process_time)))
            
            self.task_queue.put(("done", str(output_dir)))
        
        except Exception as e:
            import traceback
            error_detail = traceback.format_exc()
            self.task_queue.put(("error", f"{str(e)}\n\n{error_detail}"))
    
    def _check_queue(self):
        """Kiểm tra queue từ worker thread."""
        try:
            while True:
                msg_type, data = self.task_queue.get_nowait()
                
                if msg_type == "log":
                    self.progress_frame.log(data)
                
                elif msg_type == "progress":
                    self.progress_frame.set_progress(data)
                
                elif msg_type == "stats":
                    files, time_spent = data
                    self.total_files_created += files
                    self.total_time_spent += time_spent
                    self._update_status()
                
                elif msg_type == "done":
                    self.is_processing = False
                    self.generate_btn.configure(state="normal", text="🚀 Generate (Tạo giọng)")
                    self.open_output_btn.configure(state="normal")
                    messagebox.showinfo("Thành công", f"✓ Đã hoàn tất!\n\nOutput: {data}")
                
                elif msg_type == "error":
                    self.is_processing = False
                    self.generate_btn.configure(state="normal", text="🚀 Generate (Tạo giọng)")
                    messagebox.showerror("Lỗi", f"Có lỗi xảy ra:\n\n{data}")
                    self.progress_frame.log(f"✗ LỖI: {data}")
        
        except queue.Empty:
            pass
        
        finally:
            self.after(100, self._check_queue)
    
    def _update_status(self):
        """Cập nhật status bar."""
        model_short = self.config.get('model_name', '').split('/')[-1]
        self.status_label.configure(
            text=f"Model: {model_short} | SR: {self.config.get('sample_rate')}Hz | "
                 f"Files: {self.total_files_created} | Time: {self.total_time_spent:.1f}s"
        )
    
    def _open_output_folder(self):
        """Mở folder output."""
        output_dir = self.config.get('output_dir', './outputs')
        if os.path.exists(output_dir):
            os.startfile(output_dir)


class RecorderWindow(ctk.CTkToplevel):
    """Cửa sổ ghi âm - UPDATED."""
    
    def __init__(self, parent, speaker_picker, config, validate_callback):
        super().__init__(parent)
        
        self.speaker_picker = speaker_picker
        self.config = config
        self.validate_callback = validate_callback
        self.recorded_audio = None
        self.recorded_sr = config.get('record_sample_rate', 22050)
        
        self.title("Ghi âm mẫu")
        self.geometry("550x450")
        self.grab_set()
        
        # Info banner
        info_frame = ctk.CTkFrame(self, fg_color="#2B2B2B")
        info_frame.pack(fill="x", padx=10, pady=10)
        
        ctk.CTkLabel(
            info_frame,
            text="💡 Ghi âm rõ ràng, 5-10s, nói tự nhiên, môi trường yên tĩnh",
            font=("Arial", 11),
            text_color="#4CAF50"
        ).pack(pady=8)
        
        # Device selector
        device_frame = ctk.CTkFrame(self)
        device_frame.pack(fill="x", padx=10, pady=10)
        
        ctk.CTkLabel(device_frame, text="Input Device:", font=("Arial", 12, "bold")).pack(anchor="w", padx=5, pady=5)
        
        devices = list_input_devices()
        device_names = [f"[{idx}] {name}" for idx, name in devices]
        self.device_ids = [idx for idx, _ in devices]
        
        self.device_combo = ctk.CTkComboBox(
            device_frame,
            values=device_names if device_names else ["No devices found"],
            width=450,
            state="readonly"
        )
        self.device_combo.pack(padx=5, pady=5)
        if device_names:
            self.device_combo.set(device_names[0])
        
        # Duration
        duration_frame = ctk.CTkFrame(self)
        duration_frame.pack(fill="x", padx=10, pady=10)
        
        ctk.CTkLabel(duration_frame, text="Thời lượng (giây):", font=("Arial", 12, "bold")).pack(side="left", padx=5)
        self.duration_entry = ctk.CTkEntry(duration_frame, width=80)
        self.duration_entry.insert(0, str(config.get('record_duration', 10)))
        self.duration_entry.pack(side="left", padx=5)
        
        # Buttons
        btn_frame = ctk.CTkFrame(self)
        btn_frame.pack(pady=20)
        
        self.record_btn = ctk.CTkButton(
            btn_frame,
            text="⏺ Start Recording",
            command=self._start_recording,
            width=160,
            height=35,
            font=("Arial", 12, "bold"),
            fg_color="#E53935"
        )
        self.record_btn.grid(row=0, column=0, padx=5, pady=5)
        
        self.play_btn = ctk.CTkButton(
            btn_frame,
            text="▶ Play",
            command=self._play_recording,
            width=100,
            state="disabled"
        )
        self.play_btn.grid(row=0, column=1, padx=5, pady=5)
        
        self.save_btn = ctk.CTkButton(
            btn_frame,
            text="💾 Dùng mẫu này",
            command=self._use_recording,
            width=160,
            height=35,
            font=("Arial", 12, "bold"),
            state="disabled",
            fg_color="#4CAF50"
        )
        self.save_btn.grid(row=1, column=0, columnspan=2, pady=10)
        
        # Status
        self.status_label = ctk.CTkLabel(
            self, 
            text="Sẵn sàng ghi âm", 
            text_color="gray",
            font=("Arial", 11)
        )
        self.status_label.pack(pady=10)
    
    def _start_recording(self):
        """Bắt đầu ghi âm."""
        try:
            duration = float(self.duration_entry.get())
            if duration < 3 or duration > 30:
                messagebox.showerror("Lỗi", "Thời lượng phải từ 3-30 giây")
                return
            
            device_idx = None
            if self.device_ids:
                combo_idx = self.device_combo.current() if hasattr(self.device_combo, 'current') else 0
                device_idx = self.device_ids[combo_idx]
            
            self.status_label.configure(text=f"🔴 Đang ghi âm {duration}s...", text_color="red")
            self.record_btn.configure(state="disabled")
            self.update()
            
            # Record in thread
            def record_thread():
                from core.recorder import record
                self.recorded_audio = record(duration, self.recorded_sr, channels=1, device=device_idx)
                self.after(0, self._recording_done)
            
            threading.Thread(target=record_thread, daemon=True).start()
        
        except ValueError:
            messagebox.showerror("Lỗi", "Thời lượng không hợp lệ!")
        except Exception as e:
            messagebox.showerror("Lỗi", f"Không thể ghi âm:\n{e}")
            self.status_label.configure(text="Lỗi!", text_color="red")
            self.record_btn.configure(state="normal")
    
    def _recording_done(self):
        """Callback sau khi ghi âm xong."""
        self.status_label.configure(text="✓ Ghi âm hoàn tất! Nghe thử và lưu.", text_color="green")
        self.record_btn.configure(state="normal", text="⏺ Ghi lại")
        self.play_btn.configure(state="normal")
        self.save_btn.configure(state="normal")
    
    def _play_recording(self):
        """Phát lại recording."""
        if self.recorded_audio is not None:
            from core.recorder import play
            self.status_label.configure(text="▶ Đang phát...", text_color="blue")
            threading.Thread(
                target=lambda: [play(self.recorded_audio, self.recorded_sr), 
                               self.after(0, lambda: self.status_label.configure(text="✓ Phát xong", text_color="green"))],
                daemon=True
            ).start()
    
    def _use_recording(self):
        """Lưu recording và dùng làm speaker sample."""
        if self.recorded_audio is None:
            return
        
        # Save to temp
        temp_dir = Path(self.config.get('voice_cache_dir', './voice_cache'))
        temp_dir.mkdir(parents=True, exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        temp_path = temp_dir / f"recorded_{timestamp}.wav"
        
        from core.audio import save_wav
        save_wav(self.recorded_audio, self.recorded_sr, str(temp_path))
        
        # Set vào speaker picker
        self.speaker_picker.set(str(temp_path))
        
        # Validate
        if self.validate_callback:
            self.validate_callback()
        
        messagebox.showinfo("Thành công", f"✓ Đã lưu mẫu:\n{temp_path.name}")
        self.destroy()
