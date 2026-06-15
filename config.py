import os

# Base paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODELS_DIR = os.path.join(BASE_DIR, 'models')
INPUT_DIR = os.path.join(BASE_DIR, 'input')
OUTPUT_DIR = os.path.join(BASE_DIR, 'output')

# Video Input/Output
_input_files = [f for f in os.listdir(INPUT_DIR) if f.endswith(('.mp4', '.avi', '.mkv', '.mov'))]
INPUT_VIDEO = os.path.join(INPUT_DIR, _input_files[0]) if _input_files else 0
OUTPUT_VIDEO = os.path.join(OUTPUT_DIR, 'output.mp4')
VIOLATIONS_CSV = os.path.join(OUTPUT_DIR, 'violations.csv')

# Models
# Auto-downloaded by ultralytics if not present
YOLO_VEHICLE_MODEL = "yolov8n.pt" 
# We'll use a pre-trained model or just assume 'yolov8n.pt' for now.
# In a real scenario, you'd use a custom trained helmet detection model.
# For demonstration purposes, we'll try to use standard YOLOv8n to detect persons on motorcycles 
# and simulate helmet detection or use a specific weights file if provided later.
YOLO_HELMET_MODEL = os.path.join(MODELS_DIR, 'helmet_model.pt')

# Target classes for vehicles in COCO dataset:
# 2: car, 3: motorcycle, 5: bus, 7: truck
VEHICLE_CLASSES = [2, 3, 5, 7]

# Target class for person in COCO:
# 0: person
PERSON_CLASS = [0]

import json

SETTINGS_FILE = os.path.join(BASE_DIR, 'settings.json')

def get_dynamic_settings():
    """Loads line coordinates from settings.json or creates it with defaults."""
    default_settings = {
        "speed_line_1_y": 400,
        "speed_line_2_y": 600,
        "stop_line_y": 500
    }
    
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, 'r') as f:
                settings = json.load(f)
                default_settings.update(settings)
        except Exception:
            pass
            
    # Save back to ensure file exists
    try:
        with open(SETTINGS_FILE, 'w') as f:
            json.dump(default_settings, f, indent=4)
    except Exception:
        pass
        
    return default_settings

# Provide backward-compatible default values (used if dynamic fetching isn't called)
_ds = get_dynamic_settings()
SPEED_LINE_1 = [(100, _ds["speed_line_1_y"]), (2000, _ds["speed_line_1_y"])]
SPEED_LINE_2 = [(100, _ds["speed_line_2_y"]), (2000, _ds["speed_line_2_y"])]
STOP_LINE = [(100, _ds["stop_line_y"]), (2000, _ds["stop_line_y"])]

# Real-world distance between the two lines in meters
DISTANCE_METERS = 10.0 

# ANPR Settings
ANPR_ENABLED = True
# Only run OCR when a violation is detected to save compute
OCR_ON_VIOLATION_ONLY = True

# Traffic Light Settings
# Simulated traffic signal timings in seconds
ENABLE_TRAFFIC_LIGHT_SIMULATION = True
TL_GREEN_TIME = 10
TL_RED_TIME = 5

# Display settings
DISPLAY_WIDTH = 1280
DISPLAY_HEIGHT = 720

# Speed Limit for Violation Detection
SPEED_LIMIT_KMH = 60.0

# Unique Features Settings

# 1 = Top to Bottom, -1 = Bottom to Top, None = Two-Way Street (Disabled)
WRONG_WAY_ALLOWED_DIR = None 

# Privacy Guard
ENABLE_PRIVACY_BLUR = True
