#!/usr/bin/env python3
"""
Dual Camera Capture and Display Program
Captures frames from two cameras, displays them side by side, and records video.
Supports UYVY format with highest available resolution.
"""

import cv2
import numpy as np
import threading
import time
import argparse
import sys
from datetime import datetime
import os

# Fix Qt display issues
import os
os.environ['QT_QPA_PLATFORM'] = 'xcb'
try:
    # Try to use X11 forwarding if available
    import subprocess
    result = subprocess.run(['xset', 'q'], capture_output=True)
    if result.returncode != 0:
        # No X11 display available, use alternative backend
        cv2.namedWindow('test', cv2.WINDOW_NORMAL)
        cv2.destroyWindow('test')
except:
    pass

class DualCameraCapture:
    def __init__(self, camera1_id=0, camera2_id=1, target_width=2592, target_height=1944, use_mjpg=True):
        self.camera1_id = camera1_id
        self.camera2_id = camera2_id
        self.target_width = target_width
        self.target_height = target_height
        self.use_mjpg = use_mjpg
        
        # Initialize cameras
        self.cap1 = None
        self.cap2 = None
        
        # Frame storage
        self.frame1 = None
        self.frame2 = None
        self.frame1_lock = threading.Lock()
        self.frame2_lock = threading.Lock()
        
        # Recording
        self.recording = False
        self.video_writer = None
        self.output_filename = None
        
        # Control flags
        self.running = True
        self.streaming = True  # New flag to control camera streaming
        
        # Performance tracking
        self.fps_counter1 = 0
        self.fps_counter2 = 0
        self.fps_start_time = time.time()
        self.actual_fps1 = 0.0
        self.actual_fps2 = 0.0
        self.last_fps_update = time.time()
        
        # Camera info storage
        self.camera1_info = {"width": 0, "height": 0, "format": "", "fps": 0}
        self.camera2_info = {"width": 0, "height": 0, "format": "", "fps": 0}
        
    def list_camera_capabilities(self, camera_id):
        """List available camera formats and resolutions"""
        print(f"\n=== Camera {camera_id} Capabilities ===")
        cap = cv2.VideoCapture(camera_id)
        if not cap.isOpened():
            print(f"Camera {camera_id} not available")
            return False
            
        # Test both MJPG and UYVY formats
        print("Testing formats:")
        formats_to_test = [
            ('MJPG', cv2.VideoWriter_fourcc('M', 'J', 'P', 'G')),
            ('UYVY', cv2.VideoWriter_fourcc('U', 'Y', 'V', 'Y'))
        ]
        
        supported_formats = []
        for format_name, fourcc in formats_to_test:
            cap.set(cv2.CAP_PROP_FOURCC, fourcc)
            actual_fourcc = int(cap.get(cv2.CAP_PROP_FOURCC))
            actual_format = chr(actual_fourcc & 0xFF) + chr((actual_fourcc >> 8) & 0xFF) + chr((actual_fourcc >> 16) & 0xFF) + chr((actual_fourcc >> 24) & 0xFF)
            if actual_format == format_name:
                supported_formats.append(format_name)
                print(f"  ✓ {format_name} supported")
            else:
                print(f"  ✗ {format_name} not supported (got {actual_format})")
        
        if not supported_formats:
            print("  Warning: No preferred formats supported")
            
        # Set to preferred format for resolution testing
        if self.use_mjpg and 'MJPG' in supported_formats:
            cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc('M', 'J', 'P', 'G'))
            test_format = "MJPG"
        else:
            cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc('U', 'Y', 'V', 'Y'))
            test_format = "UYVY"
        
        print(f"\nTesting resolutions with {test_format} format:")
        # Test different resolutions
        test_resolutions = [
            (2592, 1944),  # 5MP
            (1920, 1080),  # Full HD
            (1280, 720),   # HD
            (640, 480),    # VGA
        ]
        
        supported_resolutions = []
        for width, height in test_resolutions:
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
            
            actual_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            actual_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            
            if actual_width == width and actual_height == height:
                supported_resolutions.append((width, height))
                print(f"  ✓ {width}x{height}")
            else:
                print(f"  ✗ {width}x{height} (got {actual_width}x{actual_height})")
        
        # Get current format info
        fourcc = int(cap.get(cv2.CAP_PROP_FOURCC))
        fourcc_str = chr(fourcc & 0xFF) + chr((fourcc >> 8) & 0xFF) + chr((fourcc >> 16) & 0xFF) + chr((fourcc >> 24) & 0xFF)
        fps = cap.get(cv2.CAP_PROP_FPS)
        
        print(f"Current format: {fourcc_str}")
        print(f"Current FPS: {fps}")
        
        cap.release()
        return len(supported_resolutions) > 0
    
    def setup_camera(self, camera_id, width, height):
        """Setup camera with specified resolution and format (MJPG or UYVY)"""
        cap = cv2.VideoCapture(camera_id)
        if not cap.isOpened():
            print(f"Error: Could not open camera {camera_id}")
            return None
            
        # Set format (MJPG or UYVY)
        if self.use_mjpg:
            cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc('M', 'J', 'P', 'G'))
            print(f"Setting camera {camera_id} to MJPG format")
        else:
            cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc('U', 'Y', 'V', 'Y'))
            print(f"Setting camera {camera_id} to UYVY format")
        
        # Set resolution
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
        
        # Set buffer size to reduce latency
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        
        # Try multiple FPS values to find what works best
        # MJPG typically supports higher frame rates
        if self.use_mjpg:
            fps_candidates = [60, 30, 24, 20, 15, 10, 5]
        else:
            fps_candidates = [30, 24, 20, 15, 10, 5]
        best_fps = 0
        
        print(f"Testing FPS capabilities for camera {camera_id} ({'MJPG' if self.use_mjpg else 'UYVY'}):")
        for target_fps in fps_candidates:
            cap.set(cv2.CAP_PROP_FPS, target_fps)
            actual_fps = cap.get(cv2.CAP_PROP_FPS)
            print(f"  Requested {target_fps} FPS -> Got {actual_fps:.1f} FPS")
            
            if abs(actual_fps - target_fps) < 1.0:  # Within 1 FPS tolerance
                best_fps = target_fps
                print(f"  ✓ Using {target_fps} FPS for camera {camera_id}")
                break
        
        if best_fps == 0:
            # Fallback to whatever the camera gives us
            cap.set(cv2.CAP_PROP_FPS, 30)  # Set to max and see what we get
            best_fps = cap.get(cv2.CAP_PROP_FPS)
            print(f"  ⚠ Using fallback FPS: {best_fps:.1f}")
        
        # Verify settings
        actual_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        actual_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        actual_fps = cap.get(cv2.CAP_PROP_FPS)
        fourcc = int(cap.get(cv2.CAP_PROP_FOURCC))
        fourcc_str = chr(fourcc & 0xFF) + chr((fourcc >> 8) & 0xFF) + chr((fourcc >> 16) & 0xFF) + chr((fourcc >> 24) & 0xFF)
                
        print(f"Camera {camera_id} final setup:")
        print(f"  Resolution: {actual_width}x{actual_height}")
        print(f"  Format: {fourcc_str}")
        print(f"  FPS: {actual_fps:.1f}")
        
        # USB bandwidth warning
        if camera_id > 0 and actual_fps != best_fps:
            print(f"  ⚠ Warning: Camera {camera_id} FPS may be limited by USB bandwidth")
            print(f"    Consider using separate USB controllers or lower resolution")

        # Store camera info
        if camera_id == self.camera1_id:
            self.camera1_info = {
                "width": actual_width,
                "height": actual_height,
                "format": fourcc_str,
                "fps": actual_fps
            }
        elif camera_id == self.camera2_id:
            self.camera2_info = {
                "width": actual_width,
                "height": actual_height,
                "format": fourcc_str,
                "fps": actual_fps
            }

        return cap
    
    def disconnect_cameras(self):
        """Disconnect and release camera resources"""
        print("Disconnecting cameras...")
        if self.cap1:
            self.cap1.release()
            self.cap1 = None
        if self.cap2:
            self.cap2.release()
            self.cap2 = None
        
        # Clear frame buffers
        with self.frame1_lock:
            self.frame1 = None
        with self.frame2_lock:
            self.frame2 = None
    
    def reconnect_cameras(self):
        """Reconnect cameras with previous settings"""
        print("Reconnecting cameras...")
        try:
            # Setup cameras with the same settings
            self.cap1 = self.setup_camera(self.camera1_id, self.target_width, self.target_height)
            self.cap2 = self.setup_camera(self.camera2_id, self.target_width, self.target_height)
            
            if self.cap1 is None or self.cap2 is None:
                print("Warning: Failed to reconnect one or both cameras")
                return False
            
            print("Cameras reconnected successfully")
            return True
        except Exception as e:
            print(f"Error reconnecting cameras: {e}")
            return False
    
    def capture_camera1(self):
        """Capture frames from camera 1 in a separate thread"""
        while self.running:
            if self.cap1 is not None and self.streaming:
                ret, frame = self.cap1.read()
                if ret:
                    with self.frame1_lock:
                        self.frame1 = frame.copy()
                    self.fps_counter1 += 1
            elif not self.streaming:
                # When not streaming, sleep longer to reduce CPU usage
                time.sleep(0.1)
            time.sleep(0.01)  # Small delay to prevent excessive CPU usage
    
    def capture_camera2(self):
        """Capture frames from camera 2 in a separate thread"""
        while self.running:
            if self.cap2 is not None and self.streaming:
                ret, frame = self.cap2.read()
                if ret:
                    with self.frame2_lock:
                        self.frame2 = frame.copy()
                    self.fps_counter2 += 1
            elif not self.streaming:
                # When not streaming, sleep longer to reduce CPU usage
                time.sleep(0.1)
            time.sleep(0.01)  # Small delay to prevent excessive CPU usage
    
    def update_fps_counters(self):
        """Update actual FPS calculations"""
        current_time = time.time()
        if current_time - self.last_fps_update >= 1.0:  # Update every second
            elapsed = current_time - self.last_fps_update
            self.actual_fps1 = self.fps_counter1 / elapsed
            self.actual_fps2 = self.fps_counter2 / elapsed
            
            # Reset counters
            self.fps_counter1 = 0
            self.fps_counter2 = 0
            self.last_fps_update = current_time
    
    def draw_info_overlay(self, frame, camera_id, is_left_camera=True):
        """Draw information overlay on frame"""
        # Choose camera info
        if camera_id == self.camera1_id:
            info = self.camera1_info
            actual_fps = self.actual_fps1
        else:
            info = self.camera2_info
            actual_fps = self.actual_fps2
        
        # Overlay background (semi-transparent)
        overlay = frame.copy()
        h, w = frame.shape[:2]
        
        # Position overlay (top-left for left camera, top-right for right camera)
        if is_left_camera:
            x_start, y_start = 10, 10
        else:
            x_start, y_start = w - 430, 10
        
        # Draw background rectangle (increased height for streaming status)
        cv2.rectangle(overlay, (x_start, y_start), (x_start + 420, y_start + 500), (0, 0, 0), -1)
        cv2.addWeighted(frame, 0.7, overlay, 0.3, 0, frame)
        
        # Text properties
        font = cv2.FONT_HERSHEY_SIMPLEX
        font_scale = 1.2
        thickness = 2
        color = (0, 255, 255)  # Yellow text
        
        # Draw text information
        y_offset = y_start + 30
        line_height = 50
        
        texts = [
            f"Camera {camera_id}",
            f"Resolution: {info['width']}x{info['height']}",
            f"Format: {info['format']}",
            f"Config FPS: {info['fps']:.1f}",
            f"Actual FPS: {actual_fps:.1f}",
            f"Streaming: {'ON' if self.streaming else 'PAUSED (DISCONNECTED)'}",
            f"Recording: {'ON' if self.recording else 'OFF'}",
            f"Time: {datetime.now().strftime('%H:%M:%S')}"
        ]
        
        for i, text in enumerate(texts):
            y_pos = y_offset + (i * line_height)
            cv2.putText(frame, text, (x_start + 10, y_pos), font, font_scale, color, thickness)
        
        return frame
    
    def check_usb_bandwidth_advice(self):
        """Check for potential USB bandwidth issues and provide advice"""
        fps1 = self.camera1_info.get("fps", 0)
        fps2 = self.camera2_info.get("fps", 0)
        
        print(f"\n=== USB Bandwidth Analysis ===")
        print(f"Camera {self.camera1_id}: {fps1:.1f} FPS")
        print(f"Camera {self.camera2_id}: {fps2:.1f} FPS")
        
        # Calculate approximate bandwidth (rough estimate)
        if self.use_mjpg:
            # MJPG is compressed - typically 10:1 to 20:1 compression ratio
            # Using conservative 8:1 ratio for estimate
            compression_ratio = 8
            bytes_per_pixel = 2 / compression_ratio  # Compressed
            format_info = "MJPG (compressed ~8:1)"
        else:
            # UYVY = 2 bytes per pixel
            bytes_per_pixel = 2
            format_info = "UYVY (uncompressed)"
            
        bandwidth1 = (self.target_width * self.target_height * bytes_per_pixel * fps1) / (1024 * 1024)  # MB/s
        bandwidth2 = (self.target_width * self.target_height * bytes_per_pixel * fps2) / (1024 * 1024)  # MB/s
        total_bandwidth = bandwidth1 + bandwidth2
        
        print(f"Estimated bandwidth usage ({format_info}):")
        print(f"  Camera {self.camera1_id}: {bandwidth1:.1f} MB/s")
        print(f"  Camera {self.camera2_id}: {bandwidth2:.1f} MB/s")
        print(f"  Total: {total_bandwidth:.1f} MB/s")
        
        if abs(fps1 - fps2) > 5:
            print(f"\n⚠ WARNING: Significant FPS difference detected!")
            print(f"This usually indicates USB bandwidth limitations.")
            print(f"\nTroubleshooting suggestions:")
            print(f"1. Connect cameras to separate USB 3.0 controllers")
            print(f"2. Use lower resolution (e.g., 1920x1080)")
            print(f"3. Reduce FPS for both cameras")
            print(f"4. Check 'lsusb' and 'lsusb -t' to see USB topology")
            print(f"5. Try different USB ports (avoid hubs)")
        
        # Different warning thresholds for MJPG vs UYVY
        bandwidth_limit = 400 if not self.use_mjpg else 400  # USB 3.0 theoretical limit
        warning_threshold = 300 if not self.use_mjpg else 100  # Conservative warning threshold
        
        if total_bandwidth > warning_threshold:
            print(f"\n⚠ WARNING: Total bandwidth ({total_bandwidth:.1f} MB/s) is approaching limits")
            if total_bandwidth > bandwidth_limit:
                print(f"   This may exceed USB 3.0 capacity (~{bandwidth_limit} MB/s)")
            if self.use_mjpg:
                print(f"   Consider reducing resolution or frame rate")
            else:
                print(f"   Consider switching to MJPG format for better compression")
    
    def start_recording(self, output_dir="recordings"):
        """Start recording video"""
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
            
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.output_filename = os.path.join(output_dir, f"dual_camera_{timestamp}.avi")
        
        # Use MJPG codec for better compatibility
        fourcc = cv2.VideoWriter_fourcc(*'MJPG')
        
        # Calculate combined frame size (side by side)
        combined_width = self.target_width * 2
        combined_height = self.target_height
        
        self.video_writer = cv2.VideoWriter(
            self.output_filename, 
            fourcc, 
            24.0,  # FPS
            (combined_width, combined_height)
        )
        
        if self.video_writer.isOpened():
            self.recording = True
            print(f"Started recording to: {self.output_filename}")
        else:
            print("Error: Could not start video recording")
            self.video_writer = None
    
    def stop_recording(self):
        """Stop recording video"""
        if self.recording and self.video_writer is not None:
            self.recording = False
            self.video_writer.release()
            self.video_writer = None
            print(f"Recording saved to: {self.output_filename}")
    
    def run(self):
        """Main execution loop"""
        print("Checking camera capabilities...")
        
        # Check camera capabilities
        cam1_available = self.list_camera_capabilities(self.camera1_id)
        cam2_available = self.list_camera_capabilities(self.camera2_id)
        
        if not cam1_available or not cam2_available:
            print("Error: Both cameras must be available")
            return
        
        # Setup cameras
        format_name = "MJPG" if self.use_mjpg else "UYVY"
        print(f"\nSetting up cameras with {self.target_width}x{self.target_height} {format_name}...")
        self.cap1 = self.setup_camera(self.camera1_id, self.target_width, self.target_height)
        self.cap2 = self.setup_camera(self.camera2_id, self.target_width, self.target_height)
        
        if self.cap1 is None or self.cap2 is None:
            print("Error: Failed to setup cameras")
            return
        
        # Start capture threads
        thread1 = threading.Thread(target=self.capture_camera1, daemon=True)
        thread2 = threading.Thread(target=self.capture_camera2, daemon=True)
        
        thread1.start()
        thread2.start()
        
        # Check for USB bandwidth issues
        self.check_usb_bandwidth_advice()
        
        print("\n=== Controls ===")
        print("Press 'r' to start/stop recording")
        print("Press 'p' to pause/resume streaming")
        print("Press 'q' to quit")
        print("Press 's' to save current frame")
        print("Press 'f' to toggle fullscreen")
        
        # Display window
        window_name = "Dual Camera View"
        cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
        
        # Calculate display size (scale down for laptop screen)
        display_scale = 0.3  # Adjust this to fit your screen
        display_width = int(self.target_width * 2 * display_scale)
        display_height = int(self.target_height * display_scale)
        
        fullscreen = False
        frame_count = 0
        
        try:
            while self.running:
                # Get latest frames
                with self.frame1_lock:
                    current_frame1 = self.frame1.copy() if self.frame1 is not None else None
                
                with self.frame2_lock:
                    current_frame2 = self.frame2.copy() if self.frame2 is not None else None
                
                if current_frame1 is not None and current_frame2 is not None:
                    # Update FPS counters
                    self.update_fps_counters()
                    
                    # If streaming is paused, create a paused screen
                    if not self.streaming:
                        # Create a black frame with the same dimensions as the combined frame
                        h1, w1 = current_frame1.shape[:2]
                        h2, w2 = current_frame2.shape[:2]
                        target_height = min(h1, h2)
                        combined_width = w1 + w2
                        
                        # Create black screen
                        paused_frame = np.zeros((target_height, combined_width, 3), dtype=np.uint8)
                        
                        # Add "STREAMING PAUSED" message
                        center_x = combined_width // 2
                        center_y = target_height // 2
                        
                        cv2.putText(paused_frame, "STREAMING PAUSED", 
                                   (center_x - 200, center_y - 50), 
                                   cv2.FONT_HERSHEY_SIMPLEX, 2.0, (0, 255, 255), 3)
                        cv2.putText(paused_frame, "Cameras Disconnected", 
                                   (center_x - 150, center_y - 10), 
                                   cv2.FONT_HERSHEY_SIMPLEX, 1.0, (255, 165, 0), 2)
                        cv2.putText(paused_frame, "Press 'p' to resume", 
                                   (center_x - 150, center_y + 30), 
                                   cv2.FONT_HERSHEY_SIMPLEX, 1.0, (255, 255, 255), 2)
                        
                        combined_frame = paused_frame
                    else:
                        # Normal streaming mode
                        # Ensure both frames have the same height
                        h1, w1 = current_frame1.shape[:2]
                        h2, w2 = current_frame2.shape[:2]
                        
                        target_height = min(h1, h2)
                        if h1 != target_height:
                            current_frame1 = cv2.resize(current_frame1, (int(w1 * target_height / h1), target_height))
                        if h2 != target_height:
                            current_frame2 = cv2.resize(current_frame2, (int(w2 * target_height / h2), target_height))
                        
                        # Add info overlays to each frame
                        current_frame1 = self.draw_info_overlay(current_frame1, self.camera1_id, is_left_camera=True)
                        current_frame2 = self.draw_info_overlay(current_frame2, self.camera2_id, is_left_camera=False)
                        
                        # Combine frames side by side
                        combined_frame = np.hstack((current_frame1, current_frame2))
                        
                        # Add central recording indicator
                        if self.recording:
                            center_x = combined_frame.shape[1] // 2
                            cv2.circle(combined_frame, (center_x, 35), 20, (0, 0, 255), -1)
                            cv2.putText(combined_frame, "RECORDING", 
                                       (center_x - 80, 75), 
                                       cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 0, 255), 3)
                    
                    # Record frame if recording (only when streaming)
                    if self.recording and self.video_writer is not None and self.streaming:
                        self.video_writer.write(combined_frame)
                        frame_count += 1
                    
                    # Scale for display
                    if not fullscreen:
                        display_frame = cv2.resize(combined_frame, (display_width, display_height))
                    else:
                        display_frame = combined_frame
                    
                    cv2.imshow(window_name, display_frame)
                elif not self.streaming:
                    # Show paused screen even when no frames are available
                    paused_frame = np.zeros((int(self.target_height * display_scale), 
                                           int(self.target_width * 2 * display_scale), 3), dtype=np.uint8)
                    
                    center_x = paused_frame.shape[1] // 2
                    center_y = paused_frame.shape[0] // 2
                    
                    cv2.putText(paused_frame, "STREAMING PAUSED", 
                               (center_x - 150, center_y - 40), 
                               cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 255, 255), 2)
                    cv2.putText(paused_frame, "Cameras Disconnected", 
                               (center_x - 120, center_y - 10), 
                               cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 165, 0), 2)
                    cv2.putText(paused_frame, "Press 'p' to resume", 
                               (center_x - 100, center_y + 20), 
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 1)
                    
                    cv2.imshow(window_name, paused_frame)
                
                # Handle key presses
                key = cv2.waitKey(1) & 0xFF
                if key == ord('q'):
                    break
                elif key == ord('r'):
                    if self.recording:
                        self.stop_recording()
                    else:
                        if self.streaming:
                            self.start_recording()
                        else:
                            print("Cannot start recording while streaming is paused. Resume streaming first.")
                elif key == ord('p'):
                    if self.streaming:
                        # Stop recording if active before pausing
                        if self.recording:
                            self.stop_recording()
                            print("Recording stopped due to streaming pause")
                        
                        # Pause streaming and disconnect cameras
                        self.streaming = False
                        self.disconnect_cameras()
                        print("Streaming PAUSED - Cameras disconnected")
                    else:
                        # Resume streaming and reconnect cameras
                        if self.reconnect_cameras():
                            self.streaming = True
                            print("Streaming RESUMED - Cameras reconnected")
                        else:
                            print("Failed to reconnect cameras - remaining paused")
                elif key == ord('s'):
                    if current_frame1 is not None and current_frame2 is not None:
                        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                        filename = f"snapshot_{timestamp}.jpg"
                        cv2.imwrite(filename, combined_frame)
                        print(f"Snapshot saved: {filename}")
                elif key == ord('f'):
                    fullscreen = not fullscreen
                    if fullscreen:
                        cv2.setWindowProperty(window_name, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)
                    else:
                        cv2.setWindowProperty(window_name, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_NORMAL)
        
        except KeyboardInterrupt:
            print("\nShutting down...")
        
        finally:
            # Cleanup
            self.running = False
            if self.recording:
                self.stop_recording()
            
            if self.cap1:
                self.cap1.release()
            if self.cap2:
                self.cap2.release()
            
            cv2.destroyAllWindows()
            
            if frame_count > 0:
                print(f"Total frames recorded: {frame_count}")

def main():
    parser = argparse.ArgumentParser(description="Dual Camera Capture and Display")
    parser.add_argument("--camera1", type=int, default=0, help="Camera 1 ID (default: 0)")
    parser.add_argument("--camera2", type=int, default=1, help="Camera 2 ID (default: 1)")
    parser.add_argument("--width", type=int, default=1920, help="Target width (default: 1920)")
    parser.add_argument("--height", type=int, default=1080, help="Target height (default: 1080)")
    parser.add_argument("--format", choices=["mjpg", "uyvy"], default="mjpg", 
                       help="Camera format: mjpg (compressed, higher FPS) or uyvy (uncompressed) (default: mjpg)")
    parser.add_argument("--list-cameras", action="store_true", help="List available cameras and exit")
    
    args = parser.parse_args()
    
    if args.list_cameras:
        print("Scanning for available cameras...")
        for i in range(10):  # Check first 10 camera indices
            cap = cv2.VideoCapture(i)
            if cap.isOpened():
                print(f"Camera {i}: Available")
                cap.release()
            else:
                print(f"Camera {i}: Not available")
        return
    
    # Create and run dual camera capture
    use_mjpg = (args.format == "mjpg")
    capture = DualCameraCapture(args.camera1, args.camera2, args.width, args.height, use_mjpg)
    capture.run()

if __name__ == "__main__":
    main()
