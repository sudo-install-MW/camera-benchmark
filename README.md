# Dual Camera Capture and Display

This program captures frames from two different cameras simultaneously, displays them side by side on your laptop screen, and can record videos in UYVY format at the highest available resolution.

## Features

- **Dual Camera Support**: Captures from two cameras simultaneously
- **UYVY Format**: Uses UYVY (4:2:2 YUV) format for high-quality video
- **High Resolution**: Supports up to 2592x1944 resolution (5MP)
- **Side-by-Side Display**: Shows both camera feeds in real-time
- **Video Recording**: Records combined video streams
- **Threaded Capture**: Uses separate threads for each camera to minimize latency
- **Interactive Controls**: Keyboard shortcuts for recording, snapshots, and display options

## Requirements

- Python 3.6+
- OpenCV (opencv-python)
- NumPy
- Two USB cameras or similar video devices

## Installation

1. Install Python dependencies:
```bash
pip install -r requirements.txt
```

2. Connect your two cameras to the system

3. (Optional) Check available cameras:
```bash
python dual_camera_capture.py --list-cameras
```

## Usage

### Basic Usage
```bash
python dual_camera_capture.py
```

### Advanced Usage
```bash
# Specify camera IDs and resolution
python dual_camera_capture.py --camera1 0 --camera2 1 --width 2592 --height 1944

# List available cameras
python dual_camera_capture.py --list-cameras
```

### Command Line Arguments

- `--camera1 ID`: Camera 1 device ID (default: 0)
- `--camera2 ID`: Camera 2 device ID (default: 1)
- `--width WIDTH`: Target capture width (default: 2592)
- `--height HEIGHT`: Target capture height (default: 1944)
- `--list-cameras`: List available cameras and exit

### Interactive Controls

While the program is running, use these keyboard shortcuts:

- **'r'**: Start/stop video recording
- **'s'**: Save current frame as snapshot
- **'f'**: Toggle fullscreen display
- **'q'**: Quit the program

## Output Files

- **Video recordings**: Saved in `recordings/` directory as `dual_camera_YYYYMMDD_HHMMSS.avi`
- **Snapshots**: Saved in current directory as `snapshot_YYYYMMDD_HHMMSS.jpg`

## Technical Details

### Video Format
- **Capture Format**: UYVY (4:2:2 YUV) - provides excellent color reproduction
- **Recording Format**: MJPG (Motion JPEG) - for better compatibility
- **Frame Rate**: Up to 30 FPS (depends on camera capabilities)

### Display
- **Layout**: Side-by-side camera feeds
- **Scaling**: Automatically scaled down for laptop display (adjustable)
- **Labels**: Each camera feed is labeled with its ID
- **Recording Indicator**: Red dot appears when recording

### Performance
- **Threaded Capture**: Each camera runs in its own thread
- **Buffer Management**: Minimal buffering to reduce latency
- **Memory Efficient**: Frames are processed in real-time

## Troubleshooting

### Camera Not Detected
1. Check if cameras are properly connected
2. Run `python dual_camera_capture.py --list-cameras` to see available devices
3. Try different camera IDs (0, 1, 2, etc.)

### Resolution Issues
1. Check camera capabilities with the built-in capability scanner
2. Try lower resolutions if 2592x1944 is not supported
3. Common fallback resolutions: 1920x1080, 1280x720, 640x480

### Performance Issues
1. Reduce target resolution
2. Close other applications using cameras
3. Check USB bandwidth limitations

### Format Issues
1. The program automatically detects UYVY support
2. Falls back to default format if UYVY is not available
3. Check camera specifications for supported formats

## Camera Specifications

Based on your camera capabilities:
- **Maximum Resolution**: 2592x1944 (5MP)
- **Frame Rate**: 24 FPS at maximum resolution
- **Format**: UYVY (4:2:2 YUV)

## Examples

### Example 1: Basic Dual Camera Setup
```bash
# Start with default settings (cameras 0 and 1, max resolution)
python dual_camera_capture.py
```

### Example 2: Custom Camera IDs
```bash
# Use cameras 1 and 2 instead of 0 and 1
python dual_camera_capture.py --camera1 1 --camera2 2
```

### Example 3: Lower Resolution for Better Performance
```bash
# Use 1080p resolution for smoother operation
python dual_camera_capture.py --width 1920 --height 1080
```

## License

This project is provided as-is for educational and development purposes.
