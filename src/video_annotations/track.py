import cv2
import numpy as np

# --- Configuration ---
VIDEO_PATH = "src/video_annotations/data/video.mp4"  # Path to your video file
OUTPUT_WIDTH = 1000  # Width of flattened board view
OUTPUT_HEIGHT = 1000  # Height of flattened board view

# Global state for mouse callback
selected_points = []


def select_corners_event(event, x, y, flags, param):
    """Mouse callback to record 4 corner points on click."""
    global selected_points
    if event == cv2.EVENT_LBUTTONDOWN and len(selected_points) < 4:
        selected_points.append((x, y))


def order_points(pts):
    """Orders points: [top-left, top-right, bottom-right, bottom-left]."""
    pts = np.array(pts, dtype="float32")
    rect = np.zeros((4, 2), dtype="float32")

    s = pts.sum(axis=1)
    rect[0] = pts[np.argmin(s)]
    rect[2] = pts[np.argmax(s)]

    diff = np.diff(pts, axis=1)
    rect[1] = pts[np.argmin(diff)]
    rect[3] = pts[np.argmax(diff)]

    return rect


def process_frame(frame, fgbg):
    # Apply background subtractor to get the foreground mask
    fgmask = fgbg.apply(frame)

    # Improve mask after applying MOG2
    fgmask = cv2.medianBlur(fgmask, 3)
    # fgmask = cv2.threshold(fgmask, 10, 255, cv2.THRESH_BINARY)[1]
    #
    # # Morph to close gaps
    # kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2, 2))
    # fgmask = cv2.morphologyEx(fgmask, cv2.MORPH_CLOSE, kernel, iterations=2)
    # fgmask = cv2.dilate(fgmask, kernel, iterations=1)
    #
    # # Optional: Fill holes
    # inv = cv2.bitwise_not(fgmask)
    # mask = np.zeros((inv.shape[0] + 2, inv.shape[1] + 2), np.uint8)
    # cv2.floodFill(inv, mask, (0, 0), 255)
    # inv = cv2.bitwise_not(inv)
    # fgmask = fgmask | inv

    # Convert the foreground mask to a 3-channel image
    colored_mask = cv2.cvtColor(fgmask, cv2.COLOR_GRAY2BGR)

    # Create a colored overlay (you can choose any color)
    overlay_color = (0, 0, 255)  # Green
    colored_mask[np.where(fgmask == 255)] = overlay_color

    # Combine original frame and overlay
    overlapped_frame = cv2.addWeighted(frame, 0.5, colored_mask, 0.5, 0)

    return overlapped_frame, fgmask


def setup_blob_detector():
    """Configures OpenCV SimpleBlobDetector for liquid droplet tracking."""
    params = cv2.SimpleBlobDetector_Params()

    # Filter by Area (Adjust pixel sizes based on droplet dimensions in 600x600 view)
    params.filterByArea = True
    params.minArea = 200  # Filter out small blobs
    params.maxArea = 500  # Filter out big blobs

    params.filterByCircularity = False
    params.filterByConvexity = False
    params.filterByInertia = False

    # # Filter by Circularity (Droplets are typically circular/elliptical)
    # params.filterByCircularity = True
    # params.minCircularity = 0.3
    #
    # # Filter by Convexity
    # params.filterByConvexity = True
    # params.minConvexity = 0.5
    #
    # # Filter by Inertia (elongation)
    # params.filterByInertia = True
    # params.minInertiaRatio = 0.2

    # Create detector with params
    detector = cv2.SimpleBlobDetector_create(params)
    return detector


def main():
    global selected_points

    cap = cv2.VideoCapture(VIDEO_PATH)
    if not cap.isOpened():
        print(f"Error: Could not open video file '{VIDEO_PATH}'")
        return

    ret, first_frame = cap.read()
    if not ret:
        print("Error: Could not read first frame.")
        return

    # Step 1: Interactive Corner Selection
    window_name = "Select 4 Corners - Press ENTER when done"
    cv2.namedWindow(window_name)
    cv2.setMouseCallback(window_name, select_corners_event)

    print("\n--- INSTRUCTIONS ---")
    print("1. Click the 4 board corners on the first frame.")
    print("2. Press 'r' to reset points if needed.")
    print("3. Press ENTER or SPACE to start droplet tracking.\n")

    # while True:
    #     display_frame = first_frame.copy()
    #
    #     for i, pt in enumerate(selected_points):
    #         cv2.circle(display_frame, pt, 6, (0, 0, 255), -1)
    #         cv2.putText(
    #             display_frame,
    #             f"P{i + 1}",
    #             (pt[0] + 8, pt[1] - 8),
    #             cv2.FONT_HERSHEY_SIMPLEX,
    #             0.5,
    #             (0, 255, 0),
    #             2,
    #         )
    #
    #     if len(selected_points) > 1:
    #         for i in range(len(selected_points) - 1):
    #             cv2.line(
    #                 display_frame,
    #                 selected_points[i],
    #                 selected_points[i + 1],
    #                 (255, 0, 0),
    #                 2,
    #             )
    #     if len(selected_points) == 4:
    #         cv2.line(
    #             display_frame, selected_points[3], selected_points[0], (255, 0, 0), 2
    #         )
    #
    #     cv2.imshow(window_name, display_frame)
    #     key = cv2.waitKey(20) & 0xFF
    #
    #     if key == ord("r"):
    #         selected_points = []
    #         print("Points reset.")
    #     elif key in [13, 32]:  # Enter or Space
    #         if len(selected_points) == 4:
    #             break
    #         else:
    #             print("Please select exactly 4 points before proceeding.")
    #     elif key == 27:  # ESC
    #         cap.release()
    #         cv2.destroyAllWindows()
    #         return

    # TEST
    selected_points = [(597, 282), (2519, 300), (2504, 1969), (577, 1948)]

    cv2.destroyWindow(window_name)

    # Step 2: Compute Homography Matrix
    src_pts = order_points(selected_points)
    dst_pts = np.array(
        [
            [0, 0],
            [OUTPUT_WIDTH - 1, 0],
            [OUTPUT_WIDTH - 1, OUTPUT_HEIGHT - 1],
            [0, OUTPUT_HEIGHT - 1],
        ],
        dtype="float32",
    )

    H, _ = cv2.findHomography(src_pts, dst_pts)
    H_inv = np.linalg.inv(H)  # Inverse matrix to re-project points to raw video

    # Initialize Blob Detector and Trajectory History
    detector = setup_blob_detector()
    droplet_trails = []  # Stores recent center positions for drawing motion trails

    # Step 3: Process Video & Track Droplets
    cap.set(cv2.CAP_PROP_POS_FRAMES, 0)  # Rewind video

    fgbg = cv2.createBackgroundSubtractorMOG2(
        history=500, varThreshold=8, detectShadows=False
    )

    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break

        # Apply Perspective Warp to get flattened board view
        warped = cv2.warpPerspective(frame, H, (OUTPUT_WIDTH, OUTPUT_HEIGHT))

        # Preprocessing warped frame for blob detection
        gray_warped = cv2.cvtColor(warped, cv2.COLOR_BGR2GRAY)
        blurred = cv2.GaussianBlur(gray_warped, (5, 5), 0)

        # Custom image processing
        processedFrame, fgMask = process_frame(warped, fgbg)

        # Detect droplets (blobs) on the top-down view
        # keypoints = detector.detect(blurred)
        keypoints = detector.detect(fgMask)

        # Draw detected droplets and trails on the warped view
        current_centers = []
        for kp in keypoints:
            x, y = int(kp.pt[0]), int(kp.pt[1])
            radius = int(kp.size / 2)
            current_centers.append((x, y))

            # Draw circle and coordinates on top-down view
            cv2.circle(warped, (x, y), radius, (0, 255, 0), 2)
            cv2.circle(warped, (x, y), 2, (0, 0, 255), -1)
            cv2.putText(
                warped,
                f"({x},{y})",
                (x + 5, y - 5),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.4,
                (255, 255, 0),
                1,
            )

            # Re-project point back to the original skewed video frame
            pt_warped = np.array([[[x, y]]], dtype=np.float32)
            pt_orig = cv2.perspectiveTransform(pt_warped, H_inv)
            ox, oy = int(pt_orig[0][0][0]), int(pt_orig[0][0][1])

            # Draw tracked droplet on original raw frame
            cv2.circle(frame, (ox, oy), max(radius, 4), (0, 255, 0), 2)

        # Append frame positions to motion history
        if current_centers:
            droplet_trails.append(current_centers)
            if len(droplet_trails) > 20:  # Keep last 20 frames of movement
                droplet_trails.pop(0)

        # Draw motion trails on warped view
        for frame_pts in droplet_trails:
            for pt in frame_pts:
                cv2.circle(warped, pt, 1, (255, 0, 0), -1)

        # Outline board region on raw frame
        pts_int = src_pts.astype(np.int32).reshape((-1, 1, 2))
        cv2.polylines(frame, [pts_int], isClosed=True, color=(0, 255, 255), thickness=2)

        # Display results
        # cv2.imshow("Raw Video Tracked Droplets", frame)
        cv2.imshow("Top-Down View + Droplet Trajectories", warped)
        cv2.imshow("Top-Down View + Processed View", processedFrame)
        cv2.imshow("Top-Down View + FGMask View", fgMask)

        if cv2.waitKey(25) & 0xFF == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
