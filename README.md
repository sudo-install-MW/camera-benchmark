# Dual Camera Capture System

Simultaneous dual camera capture with high-resolution MJPG/UYVY recording and real-time display.

## Quick Setup

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Connect two cameras** and verify detection:
   ```bash
   python test_cameras.py
   ```

## Running Scripts

### 1. GUI Version (Recommended)
Real-time display with interactive controls:
```bash
python dual_camera_capture.py
```

**Controls while running:**
- `r` - Start/stop recording
- `s` - Take snapshot  
- `f` - Toggle fullscreen
- `q` - Quit

### 2. Headless Version
For servers or when display issues occur:
```bash
python dual_camera_headless.py
```
Saves frames to `captured_frames/` directory with overlays. Uses UYVY format for highest quality.

### 3. Camera Testing
Test camera availability and capabilities:
```bash
python test_cameras.py
```

## Configuration Options

All scripts support these arguments:
```bash
--camera1 0        # First camera ID (default: 0)
--camera2 1        # Second camera ID (default: 1)  
--width 1920       # Capture width (default: 1920)
--height 1080      # Capture height (default: 1080)
--format mjpg      # Format: mjpg (compressed, faster) or uyvy (uncompressed)
--list-cameras     # Show available cameras
```

**Example with custom settings:**
```bash
# High resolution with UYVY format
python dual_camera_capture.py --width 2592 --height 1944 --format uyvy

# Different cameras with MJPG (default)
python dual_camera_capture.py --camera1 1 --camera2 2 --format mjpg
```

## Output Files

- **Videos:** `recordings/dual_camera_YYYYMMDD_HHMMSS.avi` (MJPG format)
- **Snapshots:** `snapshot_YYYYMMDD_HHMMSS.jpg` 
- **Headless frames:** `captured_frames/frame_YYYYMMDD_HHMMSS_mmm_NNNNNN.jpg`

## Key Features

- **High Resolution:** Up to 2592×1944 (5MP) 
- **Dual Formats:** MJPG (compressed, up to 60 FPS) or UYVY (uncompressed, up to 30 FPS)
- **Threaded Capture:** Separate threads minimize latency
- **Auto-Detection:** Automatic camera capability scanning
- **Dual Output:** Side-by-side display and recording

## Requirements

- Python 3.6+
- OpenCV 4.8+
- Two USB cameras
- Linux/Windows/macOS support