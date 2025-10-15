"""TTS Engine wrapper for Coqui TTS - OFFICIAL VERSION."""
import torch
from TTS.api import TTS
from pathlib import Path
import unicodedata
from typing import List, Optional
import logging
import time


class TTSEngine:
    """Wrapper cho Coqui TTS official với XTTS v2 support."""
    
    # Danh sách models hỗ trợ voice cloning
    SUPPORTED_MODELS = {
        "tts_models/multilingual/multi-dataset/xtts_v2": {
            "name": "XTTS v2 (Recommended)",
            "languages": ["en", "es", "fr", "de", "it", "pt", "pl", "tr", "ru", "nl", "cs", "ar", "zh-cn", "ja", "hu", "ko", "hi"],
            "supports_vc": True,
            "sample_rate": 24000
        },
        "tts_models/multilingual/multi-dataset/your_tts": {
            "name": "YourTTS",
            "languages": ["en", "fr", "pt"],
            "supports_vc": True,
            "sample_rate": 16000
        }
    }
    
    def __init__(
        self,
        model_name: str,
        device: str,
        sample_rate: int = 24000,
        normalize: bool = True,
        auto_resample: bool = True,
        verbose: bool = False
    ):
        """
        Khởi tạo TTS Engine với Coqui TTS official.
        
        Args:
            model_name: Tên model (vd: tts_models/multilingual/multi-dataset/xtts_v2)
            device: 'cuda' hoặc 'cpu'
            sample_rate: Sample rate output
            normalize: Có chuẩn hóa âm lượng không
            auto_resample: Tự động resample input
            verbose: Log chi tiết
        """
        self.model_name = model_name
        self.device = device
        self.sample_rate = sample_rate
        self.normalize = normalize
        self.auto_resample = auto_resample
        self.verbose = verbose
        
        self.tts: Optional[TTS] = None
        self.is_loaded = False
        self.logger = logging.getLogger(__name__)
        
        # Speaker cache cho tăng tốc
        self.speaker_cache = {}
    
    def load_model(self) -> None:
        """Load model Coqui TTS (chỉ load 1 lần, được cache)."""
        if self.is_loaded and self.tts is not None:
            self.logger.info("Model đã được load và cache.")
            return
        
        self.logger.info(f"Đang load model: {self.model_name}")
        self.logger.info(f"Device: {self.device}")
        
        start_time = time.time()
        
        try:
            # Khởi tạo TTS với Coqui official API
            self.tts = TTS(
                model_name=self.model_name,
                progress_bar=True,
                gpu=(self.device == "cuda")
            )
            
            # Chuyển model sang device
            if self.device == "cuda":
                self.tts.to("cuda")
            
            self.is_loaded = True
            load_time = time.time() - start_time
            
            self.logger.info(f"✓ Model loaded successfully trong {load_time:.2f}s")
            
            # Kiểm tra model config
            if hasattr(self.tts, 'synthesizer') and hasattr(self.tts.synthesizer, 'tts_config'):
                config = self.tts.synthesizer.tts_config
                if hasattr(config, 'model_args'):
                    self.logger.info(f"Model supports voice cloning: ✓")
            
        except Exception as e:
            self.logger.error(f"Lỗi load model: {e}")
            raise
    
    def _clean_text(self, text: str) -> str:
        """
        Chuẩn hóa text (Unicode NFC, strip).
        
        Args:
            text: Raw text
        
        Returns:
            str: Cleaned text
        """
        text = unicodedata.normalize('NFC', text)
        text = text.strip()
        return text
    
    def synth_one(
        self, 
        text: str, 
        speaker_wav: str, 
        out_path: str,
        language: str = "vi",
        split_sentences: bool = True
    ) -> float:
        """
        Sinh 1 câu với voice cloning (XTTS v2).
        
        Args:
            text: Text cần sinh
            speaker_wav: Đường dẫn file giọng mẫu
            out_path: Đường dẫn file output
            language: Mã ngôn ngữ (vi, en, etc.)
            split_sentences: Tự động chia câu
        
        Returns:
            float: Thời gian xử lý (giây)
        """
        if not self.is_loaded or self.tts is None:
            raise RuntimeError("Model chưa được load. Gọi load_model() trước.")
        
        text = self._clean_text(text)
        
        if not text:
            raise ValueError("Text rỗng sau khi clean.")
        
        Path(out_path).parent.mkdir(parents=True, exist_ok=True)
        
        self.logger.info(f"Đang sinh: '{text[:50]}...'")
        start_time = time.time()
        
        try:
            # Sử dụng Coqui TTS official API cho XTTS v2
            self.tts.tts_to_file(
                text=text,
                speaker_wav=speaker_wav,  # Có thể truyền list cho multiple refs
                language=language,
                file_path=out_path,
                split_sentences=split_sentences
            )
            
            process_time = time.time() - start_time
            self.logger.info(f"✓ Đã lưu: {out_path} (thời gian: {process_time:.2f}s)")
            
            return process_time
            
        except Exception as e:
            self.logger.error(f"Lỗi synthesis: {e}")
            raise
    
    def synth_batch(
        self, 
        texts: List[str], 
        speaker_wav: str, 
        out_dir: str,
        language: str = "vi",
        prefix: str = "line"
    ) -> List[tuple]:
        """
        Sinh nhiều câu (batch mode).
        
        Args:
            texts: Danh sách text
            speaker_wav: File giọng mẫu
            out_dir: Thư mục output
            language: Mã ngôn ngữ
            prefix: Tiền tố tên file
        
        Returns:
            List[tuple]: [(file_path, process_time), ...]
        """
        out_dir = Path(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        
        results = []
        total_start = time.time()
        
        for i, text in enumerate(texts, start=1):
            try:
                out_path = out_dir / f"{prefix}_{i:03d}.wav"
                process_time = self.synth_one(text, speaker_wav, str(out_path), language)
                results.append((str(out_path), process_time))
                
            except Exception as e:
                self.logger.error(f"Lỗi dòng {i}: {e}")
                results.append((None, 0.0))
        
        total_time = time.time() - total_start
        self.logger.info(f"✓ Batch hoàn tất: {len(texts)} file trong {total_time:.2f}s")
        
        return results
    
    @classmethod
    def list_available_models(cls) -> dict:
        """
        Liệt kê các models hỗ trợ.
        
        Returns:
            dict: Thông tin models
        """
        return cls.SUPPORTED_MODELS
    
    def get_model_info(self) -> dict:
        """
        Lấy thông tin model hiện tại.
        
        Returns:
            dict: Model info
        """
        if self.model_name in self.SUPPORTED_MODELS:
            return self.SUPPORTED_MODELS[self.model_name]
        return {"name": self.model_name, "supports_vc": True}
