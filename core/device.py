"""GPU/CPU detection module."""
import torch
from typing import Tuple


def get_device() -> str:
    """
    Phát hiện thiết bị khả dụng (CUDA GPU hoặc CPU).
    
    Returns:
        str: 'cuda' nếu GPU khả dụng, ngược lại 'cpu'
    """
    return "cuda" if torch.cuda.is_available() else "cpu"


def device_label(device: str) -> Tuple[str, str]:
    """
    Tạo label hiển thị trong UI và màu tương ứng.
    
    Args:
        device: 'cuda' hoặc 'cpu'
    
    Returns:
        Tuple[str, str]: (label text, color)
    """
    if device == "cuda":
        gpu_name = torch.cuda.get_device_name(0) if torch.cuda.is_available() else ""
        label = f"Device: GPU CUDA ({gpu_name})"
        color = "#4CAF50"  # Green
    else:
        label = "Device: CPU (fallback)"
        color = "#FF9800"  # Orange
    return label, color


def get_device_info() -> dict:
    """
    Lấy thông tin chi tiết về thiết bị.
    
    Returns:
        dict: Thông tin device
    """
    device = get_device()
    info = {"device": device, "is_cuda": device == "cuda"}
    
    if info["is_cuda"]:
        info["gpu_name"] = torch.cuda.get_device_name(0)
        info["gpu_memory"] = torch.cuda.get_device_properties(0).total_memory / 1e9
    
    return info
