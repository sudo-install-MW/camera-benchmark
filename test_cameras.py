#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Camera Testing and Capability Detection Script
Tests camera availability and capabilities for the dual camera capture program.
"""

import cv2
import sys

def test_camera_availability():
    """Test which cameras are available on the system"""
    print("=== Camera Availability Test ===")
    available_cameras = []
    
    for i in range(10):  # Test first 10 camera indices
        cap = cv2.VideoCapture(i)
        if cap.isOpened():
            # Test if we can actually read a frame
            ret, frame = cap.read()
            if ret and frame is not None:
                available_cameras.append(i)
                print(f"[OK] Camera {i}: Available and functional")
                
                # Get basic info
                width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                fps = cap.get(cv2.CAP_PROP_FPS)
                print(f"    Default resolution: {width}x{height}")
                print(f"    Default FPS: {fps}")
            else:
                print(f"[FAIL] Camera {i}: Device exists but cannot read frames")
            cap.release()
        else:
            print(f"[FAIL] Camera {i}: Not available")
    
    print(f"\nTotal available cameras: {len(available_cameras)}")
    return available_cameras

def test_uyvy_support(camera_id):
    """Test if a camera supports UYVY format"""
    print(f"\n=== UYVY Format Test for Camera {camera_id} ===")
    
    cap = cv2.VideoCapture(camera_id)
    if not cap.isOpened():
        print(f"Cannot open camera {camera_id}")
        return False
    
    # Try to set UYVY format
    original_fourcc = int(cap.get(cv2.CAP_PROP_FOURCC))
    cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc('U', 'Y', 'V', 'Y'))
    new_fourcc = int(cap.get(cv2.CAP_PROP_FOURCC))
    
    # Convert fourcc to string
    def fourcc_to_string(fourcc):
        return ''.join([chr((fourcc >> 8 * i) & 0xFF) for i in range(4)])
    
    original_format = fourcc_to_string(original_fourcc)
    new_format = fourcc_to_string(new_fourcc)
    
    print(f"Original format: {original_format}")
    print(f"After setting UYVY: {new_format}")
    
    uyvy_supported = (new_format == 'UYVY')
    if uyvy_supported:
        print("[OK] UYVY format is supported")
    else:
        print("[FAIL] UYVY format is not supported")
    
    cap.release()
    return uyvy_supported

def test_high_resolution(camera_id, target_width=2592, target_height=1944):
    """Test if camera supports high resolution capture"""
    print(f"\n=== High Resolution Test for Camera {camera_id} ===")
    print(f"Testing resolution: {target_width}x{target_height}")
    
    cap = cv2.VideoCapture(camera_id)
    if not cap.isOpened():
        print(f"Cannot open camera {camera_id}")
        return False
    
    # Set target resolution
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, target_width)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, target_height)
    
    # Check actual resolution
    actual_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    actual_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    
    print(f"Requested: {target_width}x{target_height}")
    print(f"Actual: {actual_width}x{actual_height}")
    
    resolution_supported = (actual_width == target_width and actual_height == target_height)
    
    if resolution_supported:
        print("[OK] High resolution is supported")
        
        # Test frame capture at high resolution
        ret, frame = cap.read()
        if ret and frame is not None:
            print(f"[OK] Successfully captured frame at {actual_width}x{actual_height}")
            print(f"    Frame shape: {frame.shape}")
        else:
            print("[FAIL] Failed to capture frame at high resolution")
            resolution_supported = False
    else:
        print("[FAIL] High resolution is not supported")
        print(f"    Maximum available: {actual_width}x{actual_height}")
    
    cap.release()
    return resolution_supported

def test_frame_rate(camera_id, target_fps=24):
    """Test frame rate capabilities"""
    print(f"\n=== Frame Rate Test for Camera {camera_id} ===")
    
    cap = cv2.VideoCapture(camera_id)
    if not cap.isOpened():
        print(f"Cannot open camera {camera_id}")
        return False
    
    # Set target FPS
    cap.set(cv2.CAP_PROP_FPS, target_fps)
    actual_fps = cap.get(cv2.CAP_PROP_FPS)
    
    print(f"Requested FPS: {target_fps}")
    print(f"Actual FPS: {actual_fps}")
    
    if actual_fps >= target_fps * 0.9:  # Allow 10% tolerance
        print(f"[OK] Target frame rate achieved")
    else:
        print(f"[FAIL] Target frame rate not achieved")
    
    cap.release()
    return True

def run_comprehensive_test():
    """Run comprehensive camera tests"""
    print("Dual Camera System - Comprehensive Test")
    print("=" * 50)
    
    # Test camera availability
    available_cameras = test_camera_availability()
    
    if len(available_cameras) < 1:
        print(f"\n[ERROR] No cameras found")
        print("Please connect cameras and try again.")
        return False
    
    print(f"\n[SUCCESS] Found {len(available_cameras)} cameras: {available_cameras}")
    
    # Test all available cameras
    camera_results = {}
    
    print(f"\nTesting all {len(available_cameras)} cameras...")
    
    for camera_id in available_cameras:
        print(f"\n{'='*20} TESTING CAMERA {camera_id} {'='*20}")
        
        # Test UYVY support
        uyvy_support = test_uyvy_support(camera_id)
        
        # Test high resolution
        highres_support = test_high_resolution(camera_id)
        
        # Test frame rate
        fps_support = test_frame_rate(camera_id)
        
        # Store results
        camera_results[camera_id] = {
            'uyvy': uyvy_support,
            'highres': highres_support,
            'fps': fps_support,
            'all_passed': all([uyvy_support, highres_support, fps_support])
        }
    
    # Summary
    print("\n" + "=" * 60)
    print("COMPREHENSIVE TEST SUMMARY")
    print("=" * 60)
    
    for camera_id in available_cameras:
        results = camera_results[camera_id]
        print(f"Camera {camera_id}:")
        print(f"  UYVY Support: {'[OK]' if results['uyvy'] else '[FAIL]'}")
        print(f"  High Resolution: {'[OK]' if results['highres'] else '[FAIL]'}")
        print(f"  Frame Rate: {'[OK]' if results['fps'] else '[FAIL]'}")
        print(f"  Overall: {'[PASS]' if results['all_passed'] else '[PARTIAL]'}")
        print()
    
    # Find best camera combinations for dual capture
    if len(available_cameras) >= 2:
        print("=" * 60)
        print("DUAL CAMERA RECOMMENDATIONS")
        print("=" * 60)
        
        # Find cameras that passed all tests
        fully_compatible = [cam for cam, results in camera_results.items() if results['all_passed']]
        
        if len(fully_compatible) >= 2:
            print("[EXCELLENT] Multiple cameras passed all tests!")
            print("Best dual camera combinations:")
            for i in range(len(fully_compatible)):
                for j in range(i+1, len(fully_compatible)):
                    cam1, cam2 = fully_compatible[i], fully_compatible[j]
                    print(f"  * Cameras {cam1} + {cam2}: Full functionality")
                    print(f"    python dual_camera_capture.py --camera1 {cam1} --camera2 {cam2}")
        else:
            # Find best available combinations
            print("[WARNING] No camera pairs passed all tests. Best available combinations:")
            
            for i in range(len(available_cameras)):
                for j in range(i+1, len(available_cameras)):
                    cam1, cam2 = available_cameras[i], available_cameras[j]
                    r1, r2 = camera_results[cam1], camera_results[cam2]
                    
                    # Count passed tests
                    passed_tests = sum([
                        r1['uyvy'], r1['highres'], r1['fps'],
                        r2['uyvy'], r2['highres'], r2['fps']
                    ])
                    
                    print(f"  * Cameras {cam1} + {cam2}: {passed_tests}/6 tests passed")
                    if r1['highres'] and r2['highres']:
                        print(f"    python dual_camera_capture.py --camera1 {cam1} --camera2 {cam2}")
                    else:
                        print(f"    python dual_camera_capture.py --camera1 {cam1} --camera2 {cam2} --width 1920 --height 1080")
    else:
        print(f"\n[WARNING] Only {len(available_cameras)} camera(s) available. Dual capture requires at least 2 cameras.")
    
    # Overall assessment
    all_cameras_passed = all(results['all_passed'] for results in camera_results.values())
    
    print("\n" + "=" * 60)
    if all_cameras_passed:
        print("[SUCCESS] ALL CAMERAS PASSED ALL TESTS!")
    else:
        passed_count = sum(1 for results in camera_results.values() if results['all_passed'])
        print(f"[SUMMARY] {passed_count}/{len(available_cameras)} cameras passed all tests")
    
    return len(available_cameras) > 0

if __name__ == "__main__":
    try:
        success = run_comprehensive_test()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n\nTest interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\nError during testing: {e}")
        sys.exit(1)
