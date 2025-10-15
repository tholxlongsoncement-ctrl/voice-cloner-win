"""Audio processing utilities."""
import soundfile as sf
import numpy as np
import torch
import torchaudio
from pathlib import Path
from typing import Tuple, Optional


def load_wav(path: str) -> Tuple[np.ndarray, int]:
    """
    Load WAV file.
    
    Args:
        path: Đường dẫn file WAV
    
    Returns:
        Tuple[np.ndarray, int]: (waveform, sample_rate)
    """
    waveform, sr = sf.read(path, dtype='float32')
    return waveform, sr


def save_wav(waveform: np.ndarray, sr: int, out_path: str) -> None:
    """
    Lưu waveform ra file WAV.
    
    Args:
        waveform: Audio data
        sr: Sample rate
        out_path: Đường dẫn output
    """
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    sf.write(out_path, waveform, sr)


def ensure_mono_resample(
    waveform: np.ndarray, 
    sr: int, 
    target_sr: int
) -> Tuple[np.ndarray, int]:
    """
    Đảm bảo audio là mono và resample về target sample rate.
    
    Args:
        waveform: Audio data (có thể stereo hoặc mono)
        sr: Sample rate hiện tại
        target_sr: Sample rate mục tiêu
    
    Returns:
        Tuple[np.ndarray, int]: (mono_waveform, target_sr)
    """
    # Convert to mono if stereo
    if waveform.ndim > 1:
        waveform = waveform.mean(axis=1)
    
    # Resample if needed
    if sr != target_sr:
        waveform_tensor = torch.from_numpy(waveform).unsqueeze(0)
        resampler = torchaudio.transforms.Resample(sr, target_sr)
        waveform = resampler(waveform_tensor).squeeze(0).numpy()
    
    return waveform, target_sr


def normalize_audio(waveform: np.ndarray) -> np.ndarray:
    """
    Chuẩn hóa âm lượng audio.
    
    Args:
        waveform: Audio data
    
    Returns:
        np.ndarray: Normalized audio
    """
    max_val = np.abs(waveform).max()
    if max_val > 0:
        waveform = waveform / max_val * 0.95
    return waveform


def validate_audio_file(path: str, min_duration: float = 3.0) -> Tuple[bool, str]:
    """
    Kiểm tra file audio hợp lệ.
    
    Args:
        path: Đường dẫn file
        min_duration: Độ dài tối thiểu (giây)
    
    Returns:
        Tuple[bool, str]: (is_valid, message)
    """
    try:
        waveform, sr = load_wav(path)
        duration = len(waveform) / sr
        
        if duration < min_duration:
            return False, f"Audio quá ngắn ({duration:.1f}s). Cần ít nhất {min_duration}s."
        
        return True, f"Hợp lệ: {duration:.1f}s, {sr}Hz"
    
    except Exception as e:
        return False, f"Lỗi đọc file: {str(e)}"


def get_audio_duration(path: str) -> Optional[float]:
    """
    Lấy độ dài audio (giây).
    
    Args:
        path: Đường dẫn file
    
    Returns:
        Optional[float]: Duration hoặc None nếu lỗi
    """
    try:
        waveform, sr = load_wav(path)
        return len(waveform) / sr
    except:
        return None
