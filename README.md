# 🚦 RTTMVD: Real-Time Traffic Monitoring and Violation Detection

Welcome to **RTTMVD**! This is an advanced, AI-powered computer vision system designed to automate traffic law enforcement. Using state-of-the-art deep learning object detection, tracking, and Optical Character Recognition (OCR), this system can monitor video feeds in real-time, detect multiple types of traffic violations, log offender details, and present actionable insights through an interactive live dashboard.

## ✨ Key Features

* **Real-Time Object Detection & Tracking:** Leverages **YOLOv8** for high-accuracy vehicle and pedestrian detection, paired with **ByteTrack** for robust frame-by-frame object tracking.
* **Comprehensive Violation Detection:** 
  * 🛑 **Red Light Violations:** Detects vehicles crossing a virtual stop line during a red light. Includes simulated traffic light cycles with Adaptive Traffic Signal Control (ATSC).
  * 🏎️ **Speeding Detection:** Calculates vehicle speed using time-over-distance between two configurable virtual speed lines.
  * ⛔ **Wrong-Way Driving:** Tracks vehicle trajectories to flag drivers traveling against the designated flow of traffic.
  * 🏍️ **Triple Riding & Helmet Detection:** Maps riders to motorcycles to detect if a two-wheeler is carrying more than two passengers or if riders are missing helmets.
* **Automatic Number Plate Recognition (ANPR):** Integrates **EasyOCR** with advanced image preprocessing (CLAHE contrast enhancement, bilateral filtering) to accurately extract license plates from violating vehicles.
* **Tamper-Proof Logging & Privacy:** 
  * Captures high-resolution snapshots of violations.
  * Auto-generates **SHA-256 hashes** for each snapshot to ensure evidence integrity.
  * Features a **Privacy Guard** that can automatically blur the faces of riders in the saved snapshots.
* **Interactive Live Dashboard:** A sleek, dark-themed **Streamlit** dashboard that provides:
  * Live configuration of virtual lines (speed lines, stop line).
  * Dynamic analytics and data visualizations (Pie charts, Bar graphs).
  * A real-time data log of all recorded violations.
  * A gallery of violation snapshots.

## 🏗️ System Architecture

1. **Input Stage:** Captures video feeds from cameras or local video files.
2. **Detection & Tracking (`utils/detection.py`, `utils/tracking.py`):** YOLOv8 identifies vehicles/riders, and ByteTrack assigns unique IDs and tracks their movement across frames.
3. **Violation Processing (`utils/violations.py`):** Analyzes the tracks against virtual boundary lines and traffic logic to flag infractions.
4. **ANPR (`utils/anpr.py`):** Triggers EasyOCR exclusively on violating vehicles to save compute power, extracting the license plate.
5. **Data Export & UI (`main.py`, `dashboard.py`):** Draws bounding boxes and warnings on the output video stream, while simultaneously logging data to a CSV file consumed by the Streamlit dashboard.

## ⚙️ Installation

1. **Clone the repository:**
   ```bash
   git clone https://github.com/Surendar2005/RTTMVD.git
   cd RTTMVD
   ```

2. **Create a virtual environment (Optional but recommended):**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows use: venv\Scripts\activate
   ```

3. **Install dependencies:**
   Ensure you have Python 3.8+ installed, then run:
   ```bash
   pip install -r requirements.txt
   ```
   *(Note: The system requires PyTorch, OpenCV, Ultralytics, EasyOCR, Supervision, and Streamlit.)*

## 🚀 Usage

### 1. Run the Detection System
To start processing the video feed (make sure to place your test video inside the `input/` folder, or configure `config.py` to use a live webcam):
```bash
python main.py
```
This will open a real-time output window showing the detections and traffic lines. Press `q` to quit the stream.

### 2. Launch the Live Dashboard
Open a new terminal window, activate your environment, and start the Streamlit dashboard to view analytics and live snapshots:
```bash
streamlit run dashboard.py
```

## 🛠️ Configuration

You can easily adjust system parameters by editing the `config.py` file:
* **Video Input/Output:** Change `INPUT_VIDEO` to point to an RTSP stream or a different MP4 file.
* **Speed Limits:** Adjust `SPEED_LIMIT_KMH`.
* **Traffic Lights:** Toggle `ENABLE_TRAFFIC_LIGHT_SIMULATION` and modify green/red light timings.
* **Privacy:** Enable or disable `ENABLE_PRIVACY_BLUR`.

Virtual line positions (Speed lines and Stop line) can be adjusted dynamically in real-time using the sliders directly inside the Streamlit dashboard!

---
*Built with OpenCV, YOLOv8, and Streamlit.*
