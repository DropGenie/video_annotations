import numpy as np
import cv2

VIDEO_PATH = "src/video_annotations/data/video.mp4"
cap = cv2.VideoCapture(VIDEO_PATH)

bg_subtractor = cv2.createBackgroundSubtractorMOG2(
    history=2000, varThreshold=3, detectShadows=False
)
# bg_subtractor = cv2.createBackgroundSubtractorKNN(
#     history=1000, dist2Threshold=100, detectShadows=False
# )

params = cv2.SimpleBlobDetector_Params()
params.filterByArea = True
params.minArea = 500
params.maxArea = 1000
params.filterByCircularity = False
params.filterByConvexity = False
params.filterByInertia = False

detector = cv2.SimpleBlobDetector_create(params)

cv2.namedWindow("Original + Tracking", cv2.WINDOW_NORMAL)
cv2.namedWindow("Cleaned FG Mask", cv2.WINDOW_NORMAL)

display_width = 640
display_height = 360
cv2.resizeWindow("Original + Tracking", display_width, display_height)
cv2.resizeWindow("Cleaned FG Mask", display_width, display_height)

while cap.isOpened():
    ret, frame = cap.read()
    if not ret:
        break

    # 1. Get raw MOG2 foreground mask
    fg_mask = bg_subtractor.apply(frame)
    _, binary_mask = cv2.threshold(fg_mask, 250, 255, cv2.THRESH_BINARY)

    # # 2. Extract Canny edges from the original frame (grayscale)
    # gray_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    # # Blur slightly first to reduce high-frequency noise before Canny
    # blurred_frame = cv2.GaussianBlur(gray_frame, (5, 5), 0)
    # canny_edges = cv2.Canny(blurred_frame, threshold1=30, threshold2=100)
    #
    # # 3. COMBINE: Keep Canny edges ONLY inside the moving motion region (binary_mask)
    # # This prevents static background edges from interfering
    # motion_edges = cv2.bitwise_and(canny_edges, canny_edges, mask=binary_mask)
    #
    # # Merge the MOG2 binary mask with the motion-restricted Canny edges
    # combined_mask = cv2.bitwise_or(binary_mask, motion_edges)

    # 4. MORPHOLOGY: Clean noise and connect outer droplet rings
    open_kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    cleaned_mask = cv2.morphologyEx(binary_mask, cv2.MORPH_OPEN, open_kernel)

    close_kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))
    cleaned_mask = cv2.morphologyEx(cleaned_mask, cv2.MORPH_CLOSE, close_kernel)

    # 5. HOLE-FILLING: Find outer contours and fill transparent centers completely
    contours, _ = cv2.findContours(
        cleaned_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
    )

    solid_mask = np.zeros_like(cleaned_mask)
    cv2.drawContours(solid_mask, contours, -1, 255, thickness=cv2.FILLED)
    cleaned_mask = solid_mask

    # 6. BLOB DETECTION: Invert for SimpleBlobDetector (expects dark blobs on white bg)
    inverted_mask = cv2.bitwise_not(cleaned_mask)
    keypoints = detector.detect(inverted_mask)

    # 7. OVERLAY: Semi-transparent green motion highlight
    green_overlay = np.zeros_like(frame)
    green_overlay[:] = (0, 255, 0)
    motion_highlight = cv2.bitwise_and(green_overlay, green_overlay, mask=cleaned_mask)
    output_frame = cv2.addWeighted(motion_highlight, 0.35, frame, 1.0, 0)

    # Draw detected keypoints
    for kp in keypoints:
        x, y = int(kp.pt[0]), int(kp.pt[1])
        radius = max(int(kp.size) // 2, 5)

        cv2.circle(output_frame, (x, y), 3, (0, 0, 255), -1)
        cv2.circle(output_frame, (x, y), radius, (0, 255, 0), 2)

    cv2.imshow("Original + Tracking", output_frame)
    cv2.imshow("Cleaned FG Mask", cleaned_mask)

    if cv2.waitKey(1) & 0xFF == 27:
        break

cap.release()
cv2.destroyAllWindows()
