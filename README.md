# OCR Local Translate

Real-time, on-device game subtitle translator from English to Thai. Designed for low latency, zero external API costs, and seamless in-game overlay integration.

---

## Overview

OCR Local Translate captures specific screen regions (such as game dialogue boxes or subtitles), extracts text using a local ONNX OCR model, and translates the text locally using an offline neural translation model. It provides an unobtrusive, customizable overlay that sits on top of full-screen or borderless games.

---

## Key Features

- **100% Offline Translation**: Powered by local Argos Translate (CTranslate2) models. Translates on-device with zero internet connection required and no API costs.
- **Deep Translation Fallback**: Optional one-key Google Translate integration for complex sentences or deep translation comparisons.
- **Ultra-Low Latency Capture**: Leverages the Windows Desktop Duplication API (DXGI via BetterCam) for 1-3 ms screen grabbing, with automated fallback to MSS.
- **High-Performance ONNX OCR**: RapidOCR pipeline tuned with custom DBNet detection limits, dynamic scaling, and multi-threading for fast response times.
- **Stylized Font Separation**: Integrated word splitting (wordninja + camelCase regex) to handle condensed or stylized game fonts where spaces are merged.
- **Ghost Skeleton Loading UI**: Smooth shimmer waveform animation indicating translation activity without visual text jumping or flickering.
- **Interactive Shortcut Recorder**: Custom key-capture input field in settings; click and press any key combination to rebind hotkeys instantly.
- **Frameless Game Overlay**: Draggable, resizable, semi-transparent window with full lock mode (`F8`) to hide controls during gameplay.
- **In-Memory LRU Cache**: Automatically caches repeated lines and menu options, serving cached translations in under 0.01 ms.
- **Thai Grammar & Pronoun Normalization**: Context-aware pronoun replacements avoiding common gender mismatch translation quirks.

---

## System Requirements

- **Operating System**: Windows 10 / 11 (64-bit)
- **Python**: [Version 3.10 or higher (Download)](https://www.python.org/downloads/)
- **Processor**: Dual-core x86_64 CPU or higher (Multi-core recommended)
- **Memory**: Minimum 4 GB RAM
- **GPU (Optional)**: DirectX 12 compatible GPU (for DirectML) or NVIDIA GPU (for CUDA)

---

## Installation & Setup

### 1. Prerequisites

Ensure Python 3.10 or higher is installed on your machine:
- Download: [Python Official Downloads](https://www.python.org/downloads/)
- Important: Check the box **"Add python.exe to PATH"** during installation.

### 2. Clone Repository

```bash
git clone https://github.com/your-username/OCR-Local-Translate.git
cd "OCR-Local-Translate"
```

### 3. Create Virtual Environment (Recommended)

```bash
python -m venv .venv
.venv\Scripts\activate
```

### 4. Install Dependencies

```bash
pip install -r requirements.txt
```

### 5. Hardware Acceleration (Optional)

By default, the application runs on CPU using multi-threaded ONNX Runtime. For GPU acceleration:

- **For AMD, Intel, or NVIDIA GPUs (DirectML):**
  ```bash
  pip install onnxruntime-directml
  ```
  Then in Settings, set `OCR Provider` to `GPU (DirectML)`.

- **For NVIDIA GPUs with CUDA:**
  ```bash
  pip install onnxruntime-gpu
  ```
  Ensure CUDA Toolkit and cuDNN are installed, then set `OCR Provider` to `GPU (CUDA)`.

---

## Usage Guide

### 1. Launching the Application

Run the main script:

```bash
python main.py
```

On first launch, the Argos Translate English-to-Thai model package will be downloaded and installed automatically. Subsequent launches initialize instantly from local storage.

### 2. Basic Workflow

1. **Select Capture Zone**: Click the `Select Zone` button. A red/yellow bounding box will appear. Drag and resize it to cover the area where subtitles appear on your screen, then click `Confirm`.
2. **Translate (Offline)**: Press `F10` (Default) while playing. The subtitle overlay will display a smooth ghost loading animation and show the Thai translation within milliseconds.
3. **Deep Translate (Google Online)**: Press `F11` (Default) to re-translate the last captured text using Google Translate.
4. **Lock Overlay**: Press `F8` (Default) to hide the top control bar and resize grip. The overlay becomes clean and non-intrusive. Press `F8` again to unlock.

---

## Default Shortcuts

| Action | Default Hotkey | Description |
| :--- | :--- | :--- |
| **Capture & Translate** | `F10` | Captures the selected ROI, performs OCR, and translates using offline Argos model. |
| **Deep Translate** | `F11` | Translates the latest captured text using Google Translate (Online). |
| **Lock / Unlock Overlay** | `F8` | Toggles overlay control bars and resize handles for clean gameplay view. |

All hotkeys can be customized in the **Settings** dialog by simply clicking the input field and pressing your desired key combination.

---

## Architecture & Data Flow

The application isolates the graphical interface from heavy computation by utilizing a dedicated `CaptureThread` (Worker QThread) and background worker loops.

```mermaid
sequenceDiagram
    participant User
    participant MainUI as Main Window (PyQt6)
    participant Worker as CaptureThread (QThread)
    participant Grabber as Screen Capture (BetterCam/MSS)
    participant OCR as RapidOCR Engine (ONNX)
    participant Trans as Translation Engine (Argos/CTranslate2)

    User->>MainUI: Press F10 (Capture Shortcut)
    MainUI->>MainUI: Switch to Ghost Skeleton Loader
    MainUI->>Worker: trigger_capture()
    
    Worker->>Grabber: Grab screen region (QRect)
    Grabber-->>Worker: Return BGR frame (NumPy)
    
    Worker->>OCR: process_image(frame)
    Note over OCR: 2.0x Upscale + DBNet Det (Limit 736) + Rec + WordNinja
    OCR-->>Worker: Return extracted text
    
    opt If text exists and not duplicate
        Worker->>Trans: translate_local(text)
        Note over Trans: Check LRU Cache -> CTranslate2 Inference -> Pronoun Normalizer
        Trans-->>Worker: Return translated Thai text
        Worker->>MainUI: emit subtitle_ready(text, translated)
        MainUI->>MainUI: Hide Ghost Loader & Render Text
    end
```

---

## Project Structure

```
OCR-Local-Translate/
├── config.py                 # Application configuration, styles, and persistent settings
├── main.py                   # Application entry point and splash screen loader
├── requirements.txt          # Python dependencies
├── settings.json             # Saved user preferences and window positions
├── engine/
│   ├── capture.py            # Screen capture thread and BetterCam/MSS grabber
│   ├── ocr.py                # RapidOCR engine, pre-processing, and text cleanup filters
│   └── translator.py         # Offline Argos Translate and Google Translate engines
└── ui/
    ├── capture_frame.py      # Interactive ROI selector window
    ├── ghost_loader.py       # Custom ghost skeleton shimmer loading widget
    ├── main_window.py        # Main floating overlay window and controls
    └── settings_dialog.py    # Configuration dialog and key recording inputs
```

---

## Configuration Reference

Settings can be modified via the in-app **Settings** dialog or by editing `settings.json`:

- `SHORTCUT_CAPTURE`: Hotkey for local OCR and translation.
- `SHORTCUT_DEEP_TRANSLATE`: Hotkey for online Google translation.
- `SHORTCUT_LOCK_OVERLAY`: Hotkey to toggle overlay frame visibility.
- `OVERLAY_FONT_SIZE`: Font size in pixels for translated subtitles.
- `FONT_FAMILY`: Font family name used in the subtitle display.
- `ALIGNMENT`: Horizontal text alignment (`Left`, `Center`, `Right`).
- `VERTICAL_ALIGNMENT`: Vertical text alignment (`Top`, `Center`, `Bottom`).
- `WINDOW_OPACITY`: Window opacity percentage (`10` to `100`).
- `OCR_PROVIDER`: Hardware backend for OCR (`CPU`, `GPU (DirectML)`, `GPU (CUDA)`).
- `DEFAULT_ROI`: Coordinates and dimensions of the last capture region `[x, y, width, height]`.

---

## Troubleshooting & FAQ

#### 1. Hotkeys do not trigger inside exclusive full-screen games
- Some games run with elevated administrator privileges or intercept keyboard hooks. Run `python main.py` in a terminal running **As Administrator**.
- Alternatively, set the game display mode to **Borderless Windowed** or **Windowed**.

#### 2. Screen capture appears black or fails
- If `BetterCam` cannot duplicate the desktop (e.g. multi-GPU switching or protected surfaces), the system automatically falls back to `mss`.
- Ensure graphics drivers are updated and hardware acceleration is enabled.

#### 3. Text recognition has missing spaces in stylized fonts
- The OCR engine includes an automatic 2.0x CUBIC upscaler and a dictionary-based `wordninja` splitter. If a particular font remains glued, increase the capture zone height slightly to provide more context around the text.

---

## License

This project is open source and available under the [MIT License](LICENSE).
