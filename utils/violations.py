import cv2
import csv
import os
import time
import config
import threading
import math
import hashlib
from concurrent.futures import ThreadPoolExecutor

class ViolationDetector:
    def __init__(self):
        self.signal_state = "GREEN"
        self.last_switch_time = time.time()
        self.violated_ids = set() 
        self.vehicle_positions = {} 
        self.entry_times = {} 
        self.speeds = {} 
        self.initial_y_positions = {} 
        
        self.executor = ThreadPoolExecutor(max_workers=4)
        self.csv_lock = threading.Lock()
        
        if not os.path.exists(config.VIOLATIONS_CSV):
            with open(config.VIOLATIONS_CSV, mode='w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(['Timestamp', 'TrackID', 'ClassID', 'ViolationType', 'LicensePlate', 'Speed_kmh', 'SnapshotPath', 'SHA256Hash'])

    def update_signal(self, tracked_objects):
        if not getattr(config, 'ENABLE_TRAFFIC_LIGHT_SIMULATION', True):
            self.signal_state = "GREEN"
            return
            
        current_time = time.time()
        elapsed = current_time - self.last_switch_time
        
        # 6.1 Adaptive Traffic Signal Control (ATSC) & Queue Estimation
        dynamic_green_time = config.TL_GREEN_TIME
        if self.signal_state == "GREEN" and len(tracked_objects) > 8:
            dynamic_green_time += 5.0 # Extend green light if intersection is congested
            
        if self.signal_state == "GREEN" and elapsed > dynamic_green_time:
            self.signal_state = "RED"
            self.last_switch_time = current_time
        elif self.signal_state == "RED" and elapsed > config.TL_RED_TIME:
            self.signal_state = "GREEN"
            self.last_switch_time = current_time
            self.violated_ids.clear() 

    def get_line_crossing(self, track_id, bbox, line_y):
        x1, y1, x2, y2 = bbox
        cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
        crossed = False
        if track_id in self.vehicle_positions:
            prev_cx, prev_cy = self.vehicle_positions[track_id]
            if (prev_cy <= line_y and cy > line_y) or (prev_cy >= line_y and cy < line_y):
                crossed = True
        return crossed

    def check_line_crossing(self, track_id, bbox):
        ds = config.get_dynamic_settings()
        return self.get_line_crossing(track_id, bbox, ds["stop_line_y"])

    def _async_log_violation(self, frame_crop, full_frame_copy, track_id, class_id, violation_type, speed, anpr, all_riders):
        timestamp = time.strftime("%Y%m%d-%H%M%S")
        date_folder = time.strftime("%Y-%m-%d")
        
        # Secure Snapshot Archiving
        save_dir = os.path.join(config.OUTPUT_DIR, date_folder)
        os.makedirs(save_dir, exist_ok=True)
        
        snapshot_name = f"violation_{track_id}_{violation_type}_{timestamp}.jpg"
        snapshot_path = os.path.join(save_dir, snapshot_name)
        
        license_plate = "UNKNOWN"
        if frame_crop is not None and anpr:
            license_plate = anpr.extract_text(frame_crop)
            
        # Privacy Guard (Face Blurring)
        if getattr(config, 'ENABLE_PRIVACY_BLUR', False) and all_riders:
            for rider in all_riders:
                rx1, ry1, rx2, ry2 = rider['bbox']
                rx1, ry1 = max(0, rx1), max(0, ry1)
                rx2, ry2 = min(full_frame_copy.shape[1], rx2), min(full_frame_copy.shape[0], ry2)
                
                if ry2 > ry1 and rx2 > rx1:
                    roi = full_frame_copy[ry1:ry2, rx1:rx2]
                    blurred = cv2.GaussianBlur(roi, (51, 51), 0)
                    full_frame_copy[ry1:ry2, rx1:rx2] = blurred
            
        cv2.imwrite(snapshot_path, full_frame_copy)
        
        # Hash Generation for Tamper-Proofing
        with open(snapshot_path, "rb") as img_file:
            img_hash = hashlib.sha256(img_file.read()).hexdigest()
        
        with self.csv_lock:
            with open(config.VIOLATIONS_CSV, mode='a', newline='') as f:
                writer = csv.writer(f)
                writer.writerow([timestamp, track_id, class_id, violation_type, license_plate, f"{speed:.2f}", snapshot_path, img_hash])
            
        print(f"[VIOLATION] {violation_type} | ID: {track_id} | Plate: {license_plate} | Hash: {img_hash[:8]}...")

    def log_violation(self, frame, obj, violation_type, detectors=None, anpr=None, all_riders=None):
        track_id = obj['track_id']
        class_id = obj['class_id']
        
        if (track_id, violation_type) in self.violated_ids:
            return
            
        self.violated_ids.add((track_id, violation_type))
        speed = self.speeds.get(track_id, 0.0)
        
        x1, y1, x2, y2 = obj['bbox']
        vehicle_crop = frame[max(0, y1):min(frame.shape[0], y2), max(0, x1):min(frame.shape[1], x2)].copy()
        full_frame_copy = frame.copy()
        
        # If we don't have riders explicitly passed, fetch them for privacy blurring
        if all_riders is None and detectors is not None and getattr(config, 'ENABLE_PRIVACY_BLUR', False):
            all_riders = detectors.detect_riders(frame)
        
        self.executor.submit(
            self._async_log_violation, 
            vehicle_crop, full_frame_copy, track_id, class_id, violation_type, speed, anpr, all_riders
        )

    def process_violations(self, frame, tracked_objects, detectors=None, anpr=None):
        self.update_signal(tracked_objects)
        current_violations = {} 
        current_time = time.time()
        speed_limit = getattr(config, 'SPEED_LIMIT_KMH', 60.0)
        
        # Detect all persons in frame once for performance
        all_riders = detectors.detect_riders(frame) if detectors else []
        
        # Map riders to motorcycles based on intersection area
        rider_to_moto = {}
        for r_idx, rider in enumerate(all_riders):
            rx1, ry1, rx2, ry2 = rider['bbox']
            r_area = (rx2 - rx1) * (ry2 - ry1)
            if r_area <= 0: continue
            
            best_overlap = 0.3 # Minimum overlap required
            best_moto_id = None
            
            for obj in tracked_objects:
                if obj['class_id'] == 3: # Motorcycle
                    mx1, my1, mx2, my2 = obj['bbox']
                    ix1, iy1 = max(rx1, mx1), max(ry1, my1)
                    ix2, iy2 = min(rx2, mx2), min(ry2, my2)
                    iw, ih = max(0, ix2 - ix1), max(0, iy2 - iy1)
                    inter_area = iw * ih
                    if inter_area > 0:
                        overlap = inter_area / r_area
                        if overlap > best_overlap:
                            best_overlap = overlap
                            best_moto_id = obj['track_id']
                            
            if best_moto_id is not None:
                rider_to_moto[r_idx] = best_moto_id


        for obj in tracked_objects:
            t_id = obj['track_id']
            bbox = obj['bbox']
            cls_id = obj['class_id']
            x1, y1, x2, y2 = bbox
            cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
            
            # 6.2 Emergency Vehicle Preemption (EVP)
            # Assuming Buses (5) and Trucks (7) as large/emergency vehicles for simulation
            if cls_id in [5, 7]:
                self.signal_state = "GREEN"
                self.last_switch_time = current_time # Hold green light
                
            # --- 0. Wrong-Way Driving Detection ---
            if getattr(config, 'WRONG_WAY_ALLOWED_DIR', None) is not None:
                if t_id not in self.initial_y_positions:
                    self.initial_y_positions[t_id] = cy
                else:
                    y_diff = cy - self.initial_y_positions[t_id]
                    if config.WRONG_WAY_ALLOWED_DIR == 1 and y_diff < -80:
                        self.log_violation(frame, obj, "WRONG_WAY", detectors, anpr, all_riders)
                        current_violations[t_id] = "WRONG_WAY"
                    elif config.WRONG_WAY_ALLOWED_DIR == -1 and y_diff > 80:
                        self.log_violation(frame, obj, "WRONG_WAY", detectors, anpr, all_riders)
                        current_violations[t_id] = "WRONG_WAY"



            # --- 2. Speed Estimation ---
            ds = config.get_dynamic_settings()
            if self.get_line_crossing(t_id, bbox, ds["speed_line_1_y"]):
                if t_id not in self.entry_times:
                    self.entry_times[t_id] = current_time
            
            if self.get_line_crossing(t_id, bbox, ds["speed_line_2_y"]):
                if t_id in self.entry_times and t_id not in self.speeds:
                    time_delta = current_time - self.entry_times[t_id]
                    if time_delta > 0:
                        speed_mps = config.DISTANCE_METERS / time_delta
                        speed_kmh = speed_mps * 3.6
                        self.speeds[t_id] = speed_kmh
                        if speed_kmh > speed_limit:
                            self.log_violation(frame, obj, "SPEEDING", detectors, anpr, all_riders)
                            current_violations[t_id] = "SPEEDING"

            # --- 3. Red Light Violation ---
            if self.check_line_crossing(t_id, bbox):
                if self.signal_state == "RED":
                    self.log_violation(frame, obj, "RED_LIGHT_VIOLATION", detectors, anpr, all_riders)
                    current_violations[t_id] = "RED_LIGHT_VIOLATION"

            # --- 4. Helmet & Triple Riding Violation ---
            if cls_id == 3 and detectors:
                motorcycle_riders_count = sum(1 for m_id in rider_to_moto.values() if m_id == t_id)
                
                # Check helmets for assigned riders
                for r_idx, rider in enumerate(all_riders):
                    if rider_to_moto.get(r_idx) == t_id:
                        if not detectors.detect_helmet(frame, rider['bbox']):
                            self.log_violation(frame, obj, "NO_HELMET", detectors, anpr, all_riders)
                            current_violations[t_id] = "NO_HELMET"
                            break
                            
                if motorcycle_riders_count > 2:
                    self.log_violation(frame, obj, "TRIPLE_RIDING", detectors, anpr, all_riders)
                    current_violations[t_id] = "TRIPLE_RIDING"
            
            self.vehicle_positions[t_id] = (cx, cy)

        return current_violations, self.signal_state
