import cv2
import numpy as np

VIDEO_PATH = "src/video_annotations/data/video.mp4"  # Path to your video file
cap = cv2.VideoCapture(VIDEO_PATH)
bg_sub = cv2.createBackgroundSubtractorMOG2(
    history=300, varThreshold=20, detectShadows=False
)

# Window setup
WINDOW_NAME = "Transparent Droplets Tracked"
cv2.namedWindow(WINDOW_NAME, cv2.WINDOW_NORMAL)
cv2.resizeWindow(WINDOW_NAME, 1280, 720)

while cap.isOpened():
    ret, frame = cap.read()
    if not ret:
        break

    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

    # 1. Background subtraction detects refractive edges
    fg_mask = bg_sub.apply(gray)

    # 2. Morphological closing to join fragmented ring edges
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    closed_mask = cv2.morphologyEx(fg_mask, cv2.MORPH_CLOSE, kernel)

    # 3. Find contours of the ring fragments
    contours, _ = cv2.findContours(
        closed_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
    )

    # 4. Convert hollow ring contours into solid convex blobs
    solid_mask = np.zeros_like(gray)
    for cnt in contours:
        if cv2.contourArea(cnt) > 15:
            hull = cv2.convexHull(cnt)
            cv2.drawContours(solid_mask, [hull], -1, 255, thickness=cv2.FILLED)

    # 5. Extract bounding boxes from solid blobs
    solid_contours, _ = cv2.findContours(
        solid_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
    )

    for cnt in solid_contours:
        x, y, w, h = cv2.boundingRect(cnt)
        # Draw bounding box and centroid on solid droplet
        cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)

        # Calculate centroid (center of droplet)
        M = cv2.moments(cnt)
        if M["m00"] != 0:
            cx = int(M["m10"] / M["m00"])
            cy = int(M["m01"] / M["m00"])
            cv2.circle(frame, (cx, cy), 3, (0, 0, 255), -1)

    mask_bgr = cv2.cvtColor(solid_mask, cv2.COLOR_GRAY2BGR)
    combined_display = np.hstack((mask_bgr, frame))
    cv2.imshow(WINDOW_NAME, combined_display)

    if cv2.waitKey(1) & 0xFF == 27:
        break

cap.release()
cv2.destroyAllWindows()
