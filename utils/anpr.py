import cv2
import easyocr
import config
import re
import numpy as np

class ANPRDetector:
    def __init__(self):
        """
        Initialize EasyOCR reader. 
        English is usually sufficient for most number plates.
        """
        print("Initializing EasyOCR...")
        # Start without gpu=True forced, let it fallback gracefully if torch is unhappy
        self.reader = easyocr.Reader(['en'], gpu=True)

    def preprocess_plate(self, image):
        """
        Advanced preprocessing to improve OCR accuracy on license plates.
        """
        # Convert to grayscale
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        
        # Resize image to make text clearer for OCR (scale up by 2x)
        gray = cv2.resize(gray, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
        
        # Apply bilateral filter to remove noise while keeping edges sharp
        blur = cv2.bilateralFilter(gray, 11, 17, 17)
        
        # Adaptive thresholding to handle different lighting conditions
        # We don't threshold aggressively here because EasyOCR handles grayscale well,
        # but enhancing contrast helps:
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8,8))
        contrast_enhanced = clahe.apply(blur)
        
        return contrast_enhanced

    def extract_text(self, vehicle_crop):
        """
        Performs OCR on the vehicle crop to find the license plate text.
        """
        if vehicle_crop is None or vehicle_crop.size == 0:
            return "UNKNOWN"

        # Crop to the lower 60% of the vehicle where plates usually are
        h, w = vehicle_crop.shape[:2]
        crop_region = vehicle_crop[int(h*0.4):h, :]
        
        # Apply preprocessing
        processed_crop = self.preprocess_plate(crop_region)
        
        # Allowlist to only allow alphanumeric characters and common plate formats
        results = self.reader.readtext(processed_crop, allowlist='ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789- ')
        
        plates = []
        for (bbox, text, prob) in results:
            # Clean up the text further
            clean_text = re.sub(r'[^A-Z0-9]', '', text.upper())
            # Most license plates are between 4 and 10 characters
            if 4 <= len(clean_text) <= 10:
                plates.append((clean_text, prob))
        
        if not plates:
            return "UNKNOWN"
            
        # Return the most confident result
        plates.sort(key=lambda x: x[1], reverse=True)
        return plates[0][0]
