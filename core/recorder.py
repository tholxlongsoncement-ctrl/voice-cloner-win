"""Audio recording module using sounddevice."""
import sounddevice as sd
import numpy as np
from typing import List, Tuple


def list_input_devices() -> List[Tuple[int, str]]:
    """
    Liệt kê các thiết bị input audio khả dụng.
    
    Returns:
        List[Tuple[int, str]]: [(device_id, device_name), ...]
    """
    devices = []
    for i, dev in enumerate(sd.query_devices()):
        if dev['max_input_channels'] > 0:
            devices.append((i, dev['name']))
    return devices


def record(
    duration_sec: float, 
    sr: int = 22050, 
    channels: int = 1, 
    device: Optional[int] = None
) -> np.ndarray:
    """
    Ghi âm từ microphone.
    
    Args:
        duration_sec: Thời lượng ghi (giây)
        sr: Sample rate
        channels: Số kênh (1=mono, 2=stereo)
        device: Device ID (None = default)
    
    Returns:
        np.ndarray: Recorded audio
    """
    recording = sd.rec(
        int(duration_sec * sr), 
        samplerate=sr, 
        channels=channels,
        dtype='float32',
        device=device
    )
    sd.wait()  # Chờ ghi âm hoàn tất
    
    # Convert to mono if needed
    if channels > 1:
        recording = recording.mean(axis=1)
    else:
        recording = recording.squeeze()
    
    return recording


def play(waveform: np.ndarray, sr: int) -> None:
    """
    Phát audio.
    
    Args:
        waveform: Audio data
        sr: Sample rate
    """
    sd.play(waveform, sr)
    sd.wait()


def stop_playback() -> None:
    """Dừng phát audio."""
    sd.stop()
