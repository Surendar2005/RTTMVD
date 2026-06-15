import cv2
import config
import os
import time
from utils.detection import ObjectDetector
from utils.tracking import Tracker
from utils.violations import ViolationDetector
from utils.visualization import Visualizer
from utils.anpr import ANPRDetector

def main():
    # 1. Initialization
    detector = ObjectDetector()
    tracker = Tracker()
    v_detector = ViolationDetector()
    visualizer = Visualizer()
    anpr = ANPRDetector() if config.ANPR_ENABLED else None

    # Create output directory if not exists
    if not os.path.exists(config.OUTPUT_DIR):
        os.makedirs(config.OUTPUT_DIR)

    # 2. Open Video Stream
    # For demo, use a sample file or camera (0)
    video_path = config.INPUT_VIDEO if os.path.exists(config.INPUT_VIDEO) else 0
    cap = cv2.VideoCapture(video_path)
    
    if not cap.isOpened():
        print(f"Error: Could not open video source {video_path}")
        return

    # Video Writer setup
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(config.OUTPUT_VIDEO, fourcc, 20.0, (config.DISPLAY_WIDTH, config.DISPLAY_HEIGHT))

    print(f"Starting processing: {video_path}")
    print("Press 'q' to quit.")

    frame_count = 0
    total_vehicles = set()
    reconnect_attempts = 0

    try:
        while True:
            if not cap.isOpened():
                print("Camera connection lost! Attempting to reconnect...")
                time.sleep(2)
                cap = cv2.VideoCapture(video_path)
                reconnect_attempts += 1
                if reconnect_attempts > 10:
                    print("CRITICAL HARDWARE ALERT: Camera connection failed permanently.")
                    break
                continue

            ret, frame = cap.read()
            if not ret:
                # If it's a video file, break. If it's a stream, it might be a temporary drop.
                # Assuming video file for now based on config, but adding retry logic
                if isinstance(video_path, int) or "rtsp" in str(video_path).lower():
                    cap.release()
                    continue
                else:
                    break
                    
            reconnect_attempts = 0 # reset on success

            # Resize for consistent processing
            frame = cv2.resize(frame, (config.DISPLAY_WIDTH, config.DISPLAY_HEIGHT))
            
            # A. Detection
            detections = detector.detect_vehicles(frame)
            
            # B. Tracking
            tracked_objects = tracker.track_objects(detections)
            
            # Update total vehicle count
            for obj in tracked_objects:
                total_vehicles.add(obj['track_id'])
            
            # C. Violation Detection (passing anpr)
            current_violations, signal_state = v_detector.process_violations(frame, tracked_objects, detectors=detector, anpr=anpr)
            
            # D. Visualization
            visualizer.draw_lines(frame) # Now draws both stop and speed lines
            visualizer.draw_signal(frame, signal_state)
            visualizer.draw_detections(frame, tracked_objects, current_violations, speeds=v_detector.speeds)
            visualizer.show_stats(frame, len(total_vehicles), len(v_detector.violated_ids))
            
            # E. Output
            out.write(frame)
            cv2.imshow("Real-Time Traffic Monitoring", frame)
            
            frame_count += 1
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break

    except KeyboardInterrupt:
        print("Interrupted by user.")
    finally:
        # 3. Cleanup
        cap.release()
        out.release()
        cv2.destroyAllWindows()
        if hasattr(v_detector, 'executor'):
            v_detector.executor.shutdown(wait=True)
        print(f"Processing complete. Results saved in {config.OUTPUT_DIR}")

if __name__ == "__main__":
    main()
