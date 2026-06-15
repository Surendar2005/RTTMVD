from ultralytics import YOLO

try:
    model = YOLO("models/helmet_model.pt")
    print("Model loaded successfully.")
    print("Classes:")
    print(model.names)
except Exception as e:
    print(f"Error loading model: {e}")
