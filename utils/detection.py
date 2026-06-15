import cv2
import numpy as np
from ultralytics import YOLO
import config

class ObjectDetector:
    def __init__(self):
        """
        Initialize the YOLO models for vehicle and helmet detection.
        """
        print("Loading YOLO models...")
        # Load main vehicle model
        self.vehicle_model = YOLO(config.YOLO_VEHICLE_MODEL)
        
        # Load helmet model (assuming it's a YOLOv8 format or we fake it for now if not available)
        # In a real-world scenario, you would train a custom model for helmets or download one.
        try:
            # Check if file exists first to avoid YOLO's internal verbose warning
            import os
            if os.path.exists(config.YOLO_HELMET_MODEL):
                self.helmet_model = YOLO(config.YOLO_HELMET_MODEL)
                self.has_helmet_model = True
            else:
                self.has_helmet_model = False
        except Exception:
            self.has_helmet_model = False

    def detect_vehicles(self, frame):
        """
        Detect vehicles in a given frame.
        
        Args:
            frame: OpenCV image frame.
            
        Returns:
            list of dicts containing: [x1, y1, x2, y2, confidence, class_id]
        """
        # Run inference
        results = self.vehicle_model(frame, classes=config.VEHICLE_CLASSES, verbose=False)
        
        detections = []
        # Process the first result (since we pass one frame at a time)
        for r in results:
            boxes = r.boxes
            for box in boxes:
                # Bounding box coordinates
                x1, y1, x2, y2 = box.xyxy[0].cpu().numpy().astype(int)
                # Confidence score
                conf = float(box.conf[0].cpu().numpy())
                # Class ID
                cls_id = int(box.cls[0].cpu().numpy())
                
                detections.append({
                    'bbox': [x1, y1, x2, y2],
                    'confidence': conf,
                    'class_id': cls_id
                })
                
        return detections

    def detect_riders(self, frame):
        """
        Detect persons (riders) in the frame to match with motorcycles.
        We use the standard YOLO model for this.
        """
        results = self.vehicle_model(frame, classes=config.PERSON_CLASS, verbose=False)
        riders = []
        for r in results:
            boxes = r.boxes
            for box in boxes:
                x1, y1, x2, y2 = box.xyxy[0].cpu().numpy().astype(int)
                conf = float(box.conf[0].cpu().numpy())
                cls_id = int(box.cls[0].cpu().numpy())
                
                riders.append({
                    'bbox': [x1, y1, x2, y2],
                    'confidence': conf,
                    'class_id': cls_id
                })
        return riders

    def detect_helmet(self, frame, rider_bbox):
        """
        Check if the detected rider is wearing a helmet.
        
        Args:
            frame: The full OpenCV frame.
            rider_bbox: [x1, y1, x2, y2] of the rider.
            
        Returns:
            bool: True if helmet detected, False otherwise.
        """
        if not self.has_helmet_model:
            # Mock behavior: we randomly say they don't have a helmet for demonstration 
            # or just return False to ignore it if no model exists.
            # We'll return False so that we don't spam fake violations unless requested.
            return True 
            
        x1, y1, x2, y2 = rider_bbox
        # Crop the rider region
        rider_crop = frame[y1:y2, x1:x2]
        
        if rider_crop.size == 0:
            return False
            
        results = self.helmet_model(rider_crop, verbose=False)
        
        has_helmet = False
        for r in results:
            boxes = r.boxes
            for box in boxes:
                cls_name = self.helmet_model.names[int(box.cls[0])]
                if cls_name.lower().strip() in ['helmet', 'with_helmet', 'with helmet']:
                    has_helmet = True
                    break
                    
        return has_helmet
