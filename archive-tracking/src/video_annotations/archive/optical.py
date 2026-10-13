import cv2
import numpy as np

VIDEO_PATH = "src/video_annotations/data/video.mp4"  # Path to your video file
cap = cv2.VideoCapture(VIDEO_PATH)

# Fast background subtractor
bg_sub = cv2.createBackgroundSubtractorMOG2(
    history=300, varThreshold=25, detectShadows=False
)

ret, prev_frame = cap.read()
prev_gray = cv2.cvtColor(prev_frame, cv2.COLOR_BGR2GRAY)

# Resize the window to fit your display (Width, Height)
cv2.namedWindow("BG Sub + ROI Optical Flow", cv2.WINDOW_NORMAL)
cv2.resizeWindow("BG Sub + ROI Optical Flow", 1280, 720)

while cap.isOpened():
    ret, frame = cap.read()
    if not ret:
        break

    curr_gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

    # 1. Fast Background Subtraction on full frame (takes ~1ms)
    fg_mask = bg_sub.apply(curr_gray)

    # Clean mask noise
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    fg_mask = cv2.morphologyEx(fg_mask, cv2.MORPH_OPEN, kernel)

    # 2. Find contours/bounding boxes of potential droplets
    contours, _ = cv2.findContours(fg_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    # 3. Run Farneback ONLY inside the small bounding boxes
    for cnt in contours:
        if cv2.contourArea(cnt) > 100:  # Filter noise
            x, y, w, h = cv2.boundingRect(cnt)

            # Add padding around bounding box to capture optical flow borders
            pad = 5
            x1, y1 = max(0, x - pad), max(0, y - pad)
            x2, y2 = min(frame.shape[1], x + w + pad), min(frame.shape[0], y + h + pad)

            # Crop ROI from previous and current frames
            roi_prev = prev_gray[y1:y2, x1:x2]
            roi_curr = curr_gray[y1:y2, x1:x2]

            if roi_prev.shape[0] > 0 and roi_prev.shape[1] > 0:
                # Compute dense flow ONLY on this tiny sub-image (e.g., 30x30 pixels)
                flow_roi = cv2.calcOpticalFlowFarneback(
                    roi_prev,
                    roi_curr,
                    None,
                    pyr_scale=0.5,
                    levels=1,
                    winsize=9,
                    iterations=2,
                    poly_n=5,
                    poly_sigma=1.1,
                    flags=0,
                )

                # Calculate average velocity vector for this droplet
                mag, angle = cv2.cartToPolar(flow_roi[..., 0], flow_roi[..., 1])
                avg_speed = np.mean(mag)

                # Draw droplet bounding box and speed info
                cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
                cv2.putText(
                    frame,
                    f"{avg_speed:.1f} px/f",
                    (x, y - 5),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.4,
                    (0, 255, 0),
                    1,
                )

    cv2.imshow("BG Sub + ROI Optical Flow", frame)
    prev_gray = curr_gray

    if cv2.waitKey(1) & 0xFF == 27:
        break

cap.release()
cv2.destroyAllWindows()
