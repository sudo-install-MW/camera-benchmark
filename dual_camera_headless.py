#!/usr/bin/env python3
"""
Dual Camera Capture - Headless Version
Captures frames from two cameras and saves them to disk with overlay information.
Alternative when display issues occur.
"""

import cv2
import numpy as np
import threading
import time
import argparse
import sys
from datetime import datetime
import os

class DualCameraHeadless:
    def __init__(self, camera1_id=0, camera2_id=1, target_width=2592, target_height=1944):
        self.camera1_id = camera1_id
        self.camera2_id = camera2_id
        self.target_width = target_width
        self.target_height = target_height
        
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
        
        # Output directory
        self.output_dir = "captured_frames"
        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir)
    
    def setup_camera(self, camera_id, width, height):
        """Setup camera with specified resolution and UYVY format"""
        cap = cv2.VideoCapture(camera_id)
        if not cap.isOpened():
            print(f"Error: Could not open camera {camera_id}")
            return None
            
        # Set UYVY format (4:2:2 YUV)
        cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc('U', 'Y', 'V', 'Y'))
        
        # Set resolution
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
        
        # Set buffer size to reduce latency
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        
        # Try to set maximum frame rate
        cap.set(cv2.CAP_PROP_FPS, 30)
        
        # Verify settings
        actual_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        actual_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        actual_fps = cap.get(cv2.CAP_PROP_FPS)
        fourcc = int(cap.get(cv2.CAP_PROP_FOURCC))
        fourcc_str = chr(fourcc & 0xFF) + chr((fourcc >> 8) & 0xFF) + chr((fourcc >> 16) & 0xFF) + chr((fourcc >> 24) & 0xFF)
        
        print(f"Camera {camera_id} setup:")
        print(f"  Resolution: {actual_width}x{actual_height}")
        print(f"  Format: {fourcc_str}")
        print(f"  FPS: {actual_fps}")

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
    
    def capture_camera1(self):
        """Capture frames from camera 1 in a separate thread"""
        while self.running:
            if self.cap1 is not None:
                ret, frame = self.cap1.read()
                if ret:
                    with self.frame1_lock:
                        self.frame1 = frame.copy()
                    self.fps_counter1 += 1
            time.sleep(0.01)
    
    def capture_camera2(self):
        """Capture frames from camera 2 in a separate thread"""
        while self.running:
            if self.cap2 is not None:
                ret, frame = self.cap2.read()
                if ret:
                    with self.frame2_lock:
                        self.frame2 = frame.copy()
                    self.fps_counter2 += 1
            time.sleep(0.01)
    
    def update_fps_counters(self):
        """Update actual FPS calculations"""
        current_time = time.time()
        if current_time - self.last_fps_update >= 1.0:
            elapsed = current_time - self.last_fps_update
            self.actual_fps1 = self.fps_counter1 / elapsed
            self.actual_fps2 = self.fps_counter2 / elapsed
            
            self.fps_counter1 = 0
            self.fps_counter2 = 0
            self.last_fps_update = current_time
    
    def draw_info_overlay(self, frame, camera_id, is_left_camera=True):
        """Draw information overlay on frame"""
        if camera_id == self.camera1_id:
            info = self.camera1_info
            actual_fps = self.actual_fps1
        else:
            info = self.camera2_info
            actual_fps = self.actual_fps2
        
        overlay = frame.copy()
        h, w = frame.shape[:2]
        
        if is_left_camera:
            x_start, y_start = 10, 10
        else:
            x_start, y_start = w - 350, 10
        
        cv2.rectangle(overlay, (x_start, y_start), (x_start + 340, y_start + 160), (0, 0, 0), -1)
        cv2.addWeighted(frame, 0.7, overlay, 0.3, 0, frame)
        
        font = cv2.FONT_HERSHEY_SIMPLEX
        font_scale = 0.6
        thickness = 1
        color = (0, 255, 255)
        
        y_offset = y_start + 25
        line_height = 20
        
        texts = [
            f"Camera {camera_id}",
            f"Resolution: {info['width']}x{info['height']}",
            f"Format: {info['format']}",
            f"Config FPS: {info['fps']:.1f}",
            f"Actual FPS: {actual_fps:.1f}",
            f"Recording: {'ON' if self.recording else 'OFF'}",
            f"Time: {datetime.now().strftime('%H:%M:%S')}"
        ]
        
        for i, text in enumerate(texts):
            y_pos = y_offset + (i * line_height)
            cv2.putText(frame, text, (x_start + 10, y_pos), font, font_scale, color, thickness)
        
        return frame
    
    def save_frame(self, combined_frame, frame_count):
        """Save frame to disk"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]  # milliseconds
        filename = os.path.join(self.output_dir, f"frame_{timestamp}_{frame_count:06d}.jpg")
        cv2.imwrite(filename, combined_frame)
        return filename
    
    def start_recording(self, output_dir="recordings"):
        """Start recording video"""
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
            
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.output_filename = os.path.join(output_dir, f"dual_camera_{timestamp}.avi")
        
        fourcc = cv2.VideoWriter_fourcc(*'MJPG')
        combined_width = self.target_width * 2
        combined_height = self.target_height
        
        self.video_writer = cv2.VideoWriter(
            self.output_filename, 
            fourcc, 
            24.0,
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
    
    def run(self, duration=30, save_interval=1.0):
        """Run capture for specified duration"""
        print(f"Starting dual camera capture for {duration} seconds...")
        print(f"Saving frames every {save_interval} seconds to {self.output_dir}/")
        
        # Setup cameras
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
        
        # Start recording
        self.start_recording()
        
        start_time = time.time()
        last_save_time = start_time
        frame_count = 0
        
        try:
            while time.time() - start_time < duration:
                self.update_fps_counters()
                
                with self.frame1_lock:
                    current_frame1 = self.frame1.copy() if self.frame1 is not None else None
                
                with self.frame2_lock:
                    current_frame2 = self.frame2.copy() if self.frame2 is not None else None
                
                if current_frame1 is not None and current_frame2 is not None:
                    # Ensure both frames have the same height
                    h1, w1 = current_frame1.shape[:2]
                    h2, w2 = current_frame2.shape[:2]
                    
                    target_height = min(h1, h2)
                    if h1 != target_height:
                        current_frame1 = cv2.resize(current_frame1, (int(w1 * target_height / h1), target_height))
                    if h2 != target_height:
                        current_frame2 = cv2.resize(current_frame2, (int(w2 * target_height / h2), target_height))
                    
                    # Add info overlays
                    current_frame1 = self.draw_info_overlay(current_frame1, self.camera1_id, is_left_camera=True)
                    current_frame2 = self.draw_info_overlay(current_frame2, self.camera2_id, is_left_camera=False)
                    
                    # Combine frames
                    combined_frame = np.hstack((current_frame1, current_frame2))
                    
                    # Add central recording indicator
                    if self.recording:
                        center_x = combined_frame.shape[1] // 2
                        cv2.circle(combined_frame, (center_x, 30), 15, (0, 0, 255), -1)
                        cv2.putText(combined_frame, "RECORDING", 
                                   (center_x - 60, 60), 
                                   cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
                    
                    # Record frame
                    if self.recording and self.video_writer is not None:
                        self.video_writer.write(combined_frame)
                        frame_count += 1
                    
                    # Save frame to disk at intervals
                    current_time = time.time()
                    if current_time - last_save_time >= save_interval:
                        filename = self.save_frame(combined_frame, frame_count)
                        print(f"Saved frame: {filename} (FPS: {self.actual_fps1:.1f}/{self.actual_fps2:.1f})")
                        last_save_time = current_time
                
                time.sleep(0.033)  # ~30 FPS
        
        except KeyboardInterrupt:
            print("\nShutting down...")
        
        finally:
            self.running = False
            if self.recording:
                self.stop_recording()
            
            if self.cap1:
                self.cap1.release()
            if self.cap2:
                self.cap2.release()
            
            print(f"Total frames recorded: {frame_count}")
            print(f"Frames saved to: {self.output_dir}/")

def main():
    parser = argparse.ArgumentParser(description="Dual Camera Capture - Headless Version")
    parser.add_argument("--camera1", type=int, default=0, help="Camera 1 ID (default: 0)")
    parser.add_argument("--camera2", type=int, default=2, help="Camera 2 ID (default: 2)")
    parser.add_argument("--width", type=int, default=1280, help="Target width (default: 1280)")
    parser.add_argument("--height", type=int, default=720, help="Target height (default: 720)")
    parser.add_argument("--duration", type=int, default=30, help="Capture duration in seconds (default: 30)")
    parser.add_argument("--save-interval", type=float, default=1.0, help="Frame save interval in seconds (default: 1.0)")
    
    args = parser.parse_args()
    
    capture = DualCameraHeadless(args.camera1, args.camera2, args.width, args.height)
    capture.run(args.duration, args.save_interval)

if __name__ == "__main__":
    main()
