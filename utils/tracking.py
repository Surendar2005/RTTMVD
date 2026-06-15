import numpy as np
import supervision as sv

class Tracker:
    def __init__(self):
        """
        Initialize the ByteTrack tracker from the supervision library.
        ByteTrack is lightweight and very effective for vehicle tracking.
        """
        self.tracker = sv.ByteTrack()
        
    def track_objects(self, detections):
        """
        Update tracker with new detections and return tracked objects.
        
        Args:
            detections: List of dicts [{'bbox': [x1, y1, x2, y2], 'confidence': conf, 'class_id': cls_id}]
            
        Returns:
            list of dicts containing: [x1, y1, x2, y2, confidence, class_id, track_id]
        """
        if not detections:
            # Empty frame, still need to step the tracker
            empty_sv_detections = sv.Detections.empty()
            tracked_sv_detections = self.tracker.update_with_detections(empty_sv_detections)
            return []
            
        # Convert our generic detections format to supervision's Detections format
        xyxy = np.array([d['bbox'] for d in detections])
        confidence = np.array([d['confidence'] for d in detections])
        class_id = np.array([d['class_id'] for d in detections])
        
        sv_detections = sv.Detections(
            xyxy=xyxy,
            confidence=confidence,
            class_id=class_id
        )
        
        # Update tracker
        tracked_sv_detections = self.tracker.update_with_detections(sv_detections)
        
        # Convert back to our generic list of dicts format
        tracked_objects = []
        
        # In newer versions of supervision, we iterate zip
        for i in range(len(tracked_sv_detections.xyxy)):
            t_xyxy = tracked_sv_detections.xyxy[i].astype(int).tolist()
            t_conf = float(tracked_sv_detections.confidence[i]) if tracked_sv_detections.confidence is not None else 0.0
            t_cls = int(tracked_sv_detections.class_id[i]) if tracked_sv_detections.class_id is not None else -1
            t_id = int(tracked_sv_detections.tracker_id[i]) if tracked_sv_detections.tracker_id is not None else -1
            
            tracked_objects.append({
                'bbox': t_xyxy,
                'confidence': t_conf,
                'class_id': t_cls,
                'track_id': t_id
            })
            
        return tracked_objects
