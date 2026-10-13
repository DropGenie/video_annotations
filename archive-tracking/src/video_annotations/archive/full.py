import cv2
import numpy as np


class KalmanDropletTracker:
    """Simple centroid tracker with Kalman Filtering for motion prediction."""

    def __init__(self, max_disappeared=10):
        self.next_object_id = 0
        self.objects = {}  # ID -> current centroid (x, y)
        self.disappeared = {}  # ID -> consecutive missed frames count
        self.kalmans = {}  # ID -> cv2.KalmanFilter object
        self.max_disappeared = max_disappeared

    def _init_kalman(self, x, y):
        kf = cv2.KalmanFilter(4, 2)
        kf.measurementMatrix = np.array([[1, 0, 0, 0], [0, 1, 0, 0]], np.float32)
        kf.transitionMatrix = np.array(
            [[1, 0, 1, 0], [0, 1, 0, 1], [0, 0, 1, 0], [0, 0, 0, 1]], np.float32
        )
        kf.processNoiseCov = np.eye(4, dtype=np.float32) * 0.03
        kf.statePre = np.array([[x], [y], [0], [0]], np.float32)
        kf.statePost = np.array([[x], [y], [0], [0]], np.float32)
        return kf

    def update(self, detected_centroids):
        # Predict positions using Kalman Filters
        predicted_positions = {}
        for obj_id, kf in self.kalmans.items():
            prediction = kf.predict()
            predicted_positions[obj_id] = (int(prediction[0][0]), int(prediction[1][0]))

        # Handle case with no detections
        if len(detected_centroids) == 0:
            for obj_id in list(self.disappeared.keys()):
                self.disappeared[obj_id] += 1
                self.objects[obj_id] = predicted_positions[obj_id]
                if self.disappeared[obj_id] > self.max_disappeared:
                    self._deregister(obj_id)
            return self.objects

        # Handle case with no current tracked objects
        if len(self.objects) == 0:
            for centroid in detected_centroids:
                self._register(centroid)
            return self.objects

        # Match detected centroids to predicted positions via Euclidean Distance
        object_ids = list(self.objects.keys())
        predictions = [predicted_positions[i] for i in object_ids]

        distances = np.linalg.norm(
            np.array(predictions)[:, np.newaxis] - np.array(detected_centroids), axis=2
        )

        rows = distances.min(axis=1).argsort()
        cols = distances.argmin(axis=1)[rows]

        used_rows, used_cols = set(), set()

        for row, col in zip(rows, cols):
            if row in used_rows or col in used_cols:
                continue
            if distances[row, col] > 80:  # Distance threshold cutoff (in pixels)
                continue

            obj_id = object_ids[row]
            cx, cy = detected_centroids[col]

            # Correct Kalman state with measured centroid
            self.kalmans[obj_id].correct(np.array([[np.float32(cx)], [np.float32(cy)]]))
            self.objects[obj_id] = (cx, cy)
            self.disappeared[obj_id] = 0

            used_rows.add(row)
            used_cols.add(col)

        # Handle unmatched existing objects
        unused_rows = set(range(len(object_ids))) - used_rows
        for row in unused_rows:
            obj_id = object_ids[row]
            self.disappeared[obj_id] += 1
            self.objects[obj_id] = predicted_positions[obj_id]  # Use predicted path
            if self.disappeared[obj_id] > self.max_disappeared:
                self._deregister(obj_id)

        # Register new detections
        unused_cols = set(range(len(detected_centroids))) - used_cols
        for col in unused_cols:
            self._register(detected_centroids[col])

        return self.objects

    def _register(self, centroid):
        self.objects[self.next_object_id] = centroid
        self.disappeared[self.next_object_id] = 0
        self.kalmans[self.next_object_id] = self._init_kalman(centroid[0], centroid[1])
        self.next_object_id += 1

    def _deregister(self, obj_id):
        del self.objects[obj_id]
        del self.disappeared[obj_id]
        del self.kalmans[obj_id]


def track_droplets_in_video(video_path, min_contour_area=80, bg_num_frames=30):
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        print(f"Error opening video file: {video_path}")
        return

    print("Step 1: Computing static background matrix (median filter)...")
    bg_frames = []
    for _ in range(bg_num_frames):
        ret, frame = cap.read()
        if not ret:
            break
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        bg_frames.append(gray)

    if not bg_frames:
        print("Could not read frames from video.")
        return

    # Compute pixel-wise median to isolate static grid background
    background = np.median(bg_frames, axis=0).astype(dtype=np.uint8)

    # Reset video pointer back to frame 0
    cap.set(cv2.CAP_PROP_POS_FRAMES, 0)

    tracker = KalmanDropletTracker(max_disappeared=15)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))

    print("Step 2: Processing frames and tracking droplets...")

    WINDOW_NAME = "Transparent Droplets Tracked"
    cv2.namedWindow(WINDOW_NAME, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(WINDOW_NAME, 1280, 720)

    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        # 1. Background subtraction removes the static grid completely
        diff = cv2.absdiff(gray, background)

        # 2. Thresholding to isolate high-contrast moving borders
        _, thresh = cv2.threshold(diff, 20, 255, cv2.THRESH_BINARY)

        # 3. Morphological Closing joins broken border rings
        closed = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel)

        # 4. Fill interior holes of contours to form solid blobs
        contours, _ = cv2.findContours(
            closed, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
        )
        mask = np.zeros_like(closed)

        centroids = []
        for cnt in contours:
            area = cv2.contourArea(cnt)
            if area > min_contour_area:
                # Fill inner region of the border contour
                cv2.drawContours(mask, [cnt], -1, 255, thickness=cv2.FILLED)

                # Compute centroid of blob
                M = cv2.moments(cnt)
                if M["m00"] != 0:
                    cx = int(M["m10"] / M["m00"])
                    cy = int(M["m01"] / M["m00"])
                    centroids.append((cx, cy))

        # 5. Track centroids with Kalman prediction across grid occlusions
        tracked_objects = tracker.update(centroids)

        # 6. Visualization
        out_frame = frame.copy()
        for obj_id, (cx, cy) in tracked_objects.items():
            # Red circle = tracked position; Yellow label = ID
            cv2.circle(out_frame, (cx, cy), 6, (0, 0, 255), -1)
            cv2.putText(
                out_frame,
                f"Droplet #{obj_id}",
                (cx - 20, cy - 12),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (0, 255, 255),
                2,
            )

        # Stack frames side-by-side: Processed Mask | Tracked Original Frame
        mask_bgr = cv2.cvtColor(mask, cv2.COLOR_GRAY2BGR)
        combined_display = np.hstack((mask_bgr, out_frame))

        cv2.imshow(WINDOW_NAME, combined_display)

        # Press 'q' or 'ESC' to exit early
        key = cv2.waitKey(25) & 0xFF
        if key == 27 or key == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    # Replace with the path to your video file
    VIDEO_PATH = "src/video_annotations/data/video.mp4"  # Path to your video file
    track_droplets_in_video(VIDEO_PATH)
