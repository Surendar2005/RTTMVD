import cv2
import config

class Visualizer:
    def __init__(self):
        # Color mapping (BGR)
        self.colors = {
            'GREEN': (0, 255, 0),
            'RED': (0, 0, 255),
            'YELLOW': (0, 255, 255),
            'VEHICLE': (255, 191, 0),
            'TEXT': (255, 255, 255),
            'LINE': (255, 255, 0),
            'SPEED_LINE': (0, 255, 255)
        }

    def draw_lines(self, frame):
        """Draw all reference lines (stop line and speed entry/exit)."""
        ds = config.get_dynamic_settings()
        
        # Stop Line
        s_y = ds["stop_line_y"]
        s1, s2 = (100, s_y), (config.DISPLAY_WIDTH - 100, s_y)
        cv2.line(frame, s1, s2, self.colors['LINE'], 3)
        cv2.putText(frame, "STOP LINE", (s1[0], s1[1] - 10), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, self.colors['LINE'], 2)
        
        # Speed Lines
        p1_y, p2_y = ds["speed_line_1_y"], ds["speed_line_2_y"]
        p1, p2 = (100, p1_y), (config.DISPLAY_WIDTH - 100, p1_y)
        p3, p4 = (100, p2_y), (config.DISPLAY_WIDTH - 100, p2_y)
        cv2.line(frame, p1, p2, self.colors['SPEED_LINE'], 2, cv2.LINE_AA)
        cv2.line(frame, p3, p4, self.colors['SPEED_LINE'], 2, cv2.LINE_AA)
        cv2.putText(frame, "SPEED START", (p1[0], p1[1] - 5), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, self.colors['SPEED_LINE'], 1)
        cv2.putText(frame, "SPEED END", (p3[0], p3[1] - 5), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, self.colors['SPEED_LINE'], 1)

    def draw_signal(self, frame, signal_state):
        """Draw the animated traffic signal indicator."""
        # Draw a small box for the signal
        cv2.rectangle(frame, (50, 50), (150, 150), (50, 50, 50), -1)
        
        color = self.colors.get(signal_state, (255, 255, 255))
        cv2.circle(frame, (100, 100), 40, color, -1)
        cv2.putText(frame, f"SIGNAL: {signal_state}", (50, 40), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)

    def draw_detections(self, frame, tracked_objects, current_violations, speeds=None):
        """Draw bounding boxes, track IDs, speed, and violation labels."""
        for obj in tracked_objects:
            x1, y1, x2, y2 = obj['bbox']
            t_id = obj['track_id']
            
            # Default color
            box_color = self.colors['VEHICLE']
            label_prefix = ""
            
            # Speed label
            speed_text = ""
            if speeds and t_id in speeds:
                speed_text = f" {speeds[t_id]:.1f}km/h"
            
            # Change color if violation detected
            if t_id in current_violations:
                box_color = self.colors['RED']
                label_prefix = f"[{current_violations[t_id]}] "

            # Draw Box
            cv2.rectangle(frame, (x1, y1), (x2, y2), box_color, 2)
            
            # Draw Label
            label = f"{label_prefix}ID:{t_id}{speed_text}"
            (w, h), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)
            cv2.rectangle(frame, (x1, y1 - 20), (x1 + w, y1), box_color, -1)
            cv2.putText(frame, label, (x1, y1 - 5), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, self.colors['TEXT'], 2)

    def show_stats(self, frame, total_count, current_violations_count):
        """Overlay some statistics on the frame."""
        overlay = frame.copy()
        cv2.rectangle(overlay, (config.DISPLAY_WIDTH - 300, 50), 
                    (config.DISPLAY_WIDTH - 20, 150), (0, 0, 0), -1)
        alpha = 0.6
        cv2.addWeighted(overlay, alpha, frame, 1 - alpha, 0, frame)
        
        cv2.putText(frame, f"Total Vehicles: {total_count}", 
                    (config.DISPLAY_WIDTH - 280, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        cv2.putText(frame, f"Violations: {current_violations_count}", 
                    (config.DISPLAY_WIDTH - 280, 130), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
