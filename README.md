# Voice Cloner (Coqui TTS Official) - Windows Self-host

Ứng dụng Windows clone giọng nói chuyên nghiệp với **Coqui TTS official** (XTTS v2), giao diện CustomTkinter, hỗ trợ GPU/CPU tự động.

---

## ✨ Tính năng

✅ **Coqui TTS chính thức** (XTTS v2 - zero-shot voice cloning)  
✅ **GUI CustomTkinter** thân thiện, không cần CLI  
✅ **Tự động phát hiện GPU CUDA** → fallback CPU  
✅ **Voice cloning 3 giây** mẫu giọng  
✅ **Ghi âm trực tiếp** từ microphone  
✅ **Batch mode** (nhiều câu → nhiều file)  
✅ **Consent checkbox** bắt buộc (đạo đức AI)  
✅ **Model cache** tự động (chỉ tải 1 lần)  
✅ **Hỗ trợ tiếng Việt** + 16 ngôn ngữ khác  

---

## 📋 Yêu cầu hệ thống

- **Windows 10/11** (64-bit)
- **Python 3.10 - 3.11** (khuyến nghị 3.10.11)
- **RAM**: ≥8GB (CPU mode) hoặc ≥4GB (GPU mode)
- **GPU** (tùy chọn): NVIDIA với CUDA 11.8+ và ≥3GB VRAM
- **Disk**: ~2GB cho model cache

---

## 🚀 Cài đặt

### Bước 1: Clone repo

git clone https://github.com/your-repo/voice-cloner-win.git
cd voice-cloner-win

text

### Bước 2: Cài PyTorch (QUAN TRỌNG!)

#### ✅ Nếu có GPU NVIDIA (khuyến nghị):

pip install torch torchaudio --index-url https://download.pytorch.org/whl/cu118

text

#### ⚠ Nếu chỉ dùng CPU:

pip install torch torchaudio

text

> **Lưu ý**: Kiểm tra GPU của bạn tại https://pytorch.org/get-started/locally/

### Bước 3: Cài Coqui TTS + dependencies

pip install TTS
pip install -r requirements.txt

text

### Bước 4: Chạy app

python app.py

text

Lần đầu chạy sẽ tải model **XTTS v2** (~1.8GB) về cache: `C:\Users\<user>\AppData\Local\tts`

---

## 📖 Hướng dẫn sử dụng

### 1️⃣ Chọn giọng mẫu

**Cách 1: Chọn file có sẵn**
- Bấm **"Chọn file..."** → chọn file `.wav` (≥3 giây)
- App tự kiểm tra độ dài và sample rate

**Cách 2: Ghi âm trực tiếp**
- Bấm **"🎤 Ghi mẫu"**
- Chọn microphone
- Đặt thời lượng 5-10s
- Bấm **Start Recording** → nói tự nhiên
- Nghe lại → **Dùng mẫu này**

> ⚠ **Yêu cầu giọng mẫu**:
> - Độ dài: ≥3 giây (khuyến nghị 6-10s)
> - Chất lượng: rõ ràng, ít nhiễu
> - Nội dung: nói tự nhiên (không hét, không thì thầm)

### 2️⃣ Nhập text cần phát

Xin chào, tôi là trợ lý ảo được tạo bằng Coqui TTS.
Giọng của tôi được nhân bản từ mẫu giọng ban đầu.

text

**Batch mode**: Bật để mỗi dòng tạo 1 file riêng:
Đây là câu thứ nhất.
Đây là câu thứ hai.
Đây là câu thứ ba.

text
→ Kết quả: `line_001.wav`, `line_002.wav`, `line_003.wav`

### 3️⃣ Tick Consent & Generate

- ✅ Tick vào **"Tôi xác nhận có quyền sử dụng giọng này"**
- Bấm **"🚀 Generate"**
- Đợi (GPU: ~5-10s/câu, CPU: ~20-40s/câu)
- Bấm **"📁 Mở thư mục đầu ra"** để nghe kết quả

---

## ⚙️ Settings

Bấm **"⚙️ Settings"** để:

- **Đổi model** (XTTS v2, YourTTS, v.v.)
- **Đổi sample rate** (22050, 24000, 48000)
- **Đổi output folder**
- **Bật/tắt** normalize, verbose logging

> **Lưu ý**: Đổi model cần restart app để áp dụng.

---

## 🖥️ Đóng gói thành .exe

build_windows.bat

text

File exe sẽ nằm trong: `dist\VoiceCloner\VoiceCloner.exe`

**Phân phối**: Copy toàn bộ thư mục `dist\VoiceCloner\` (bao gồm `_internal\`)

---

## 🔧 Troubleshooting

### ❌ Lỗi: "torch.cuda.is_available() = False" dù có GPU

**Nguyên nhân**: Cài PyTorch CPU version  
**Giải pháp**:
pip uninstall torch torchaudio
pip install torch torchaudio --index-url https://download.pytorch.org/whl/cu118

text

### ❌ Lỗi: "CUDA out of memory"

**Nguyên nhân**: GPU VRAM < 3GB  
**Giải pháp**:
- App tự fallback CPU
- Hoặc đổi model nhẹ hơn trong Settings

### ❌ Lỗi: "No module named 'TTS'"

**Giải pháp**:
pip install TTS

text

### ❌ App bị lag khi generate

**Nguyên nhân**: Threading không hoạt động  
**Giải pháp**: Đảm bảo không chạy trong IDE debugger, chạy trực tiếp `python app.py`

### ❌ Giọng không giống mẫu

**Nguyên nhân**: Mẫu giọng quá ngắn/nhiễu  
**Giải pháp**:
- Ghi lại mẫu 6-10s
- Nói rõ ràng, môi trường yên tĩnh
- Thử nhiều mẫu khác nhau

---

## 📊 So sánh hiệu năng

| Thiết bị | Thời gian/câu (20 từ) | Batch 5 câu |
|---------|----------------------|------------|
| RTX 3060 (6GB VRAM) | ~6s | ~30s |
| RTX 4090 (24GB VRAM) | ~3s | ~15s |
| CPU i7-12700K | ~25s | ~125s |
| CPU i5-10400 | ~40s | ~200s |

---

## 🌐 Ngôn ngữ hỗ trợ (XTTS v2)

Tiếng Anh, Tây Ban Nha, Pháp, Đức, Ý, Bồ Đào Nha, Ba Lan, Thổ Nhĩ Kỳ, Nga, Hà Lan, Séc, Ả Rập, **Tiếng Việt**, Trung Quốc, Nhật, Hàn Quốc, Hindi

> Thay `language="vi"` thành `language="en"` trong code để đổi ngôn ngữ.

---

## 📝 License & Credit

- **License**: MIT
- **Coqui TTS**: https://github.com/coqui-ai/TTS (MPL 2.0)
- **CustomTkinter**: https://github.com/TomSchimansky/CustomTkinter

⚠ **Ethical Use**: Chỉ clone giọng của chính bạn hoặc có sự đồng ý rõ ràng. Không sử dụng cho mục đích lừa đảo, giả mạo.

---

## 🆘 Support

- **Issues**: https://github.com/your-repo/voice-cloner-win/issues
- **Coqui TTS Docs**: https://docs.coqui.ai/
- **Discord**: [Your Discord]

---

**Made with ❤️ using Coqui TTS**