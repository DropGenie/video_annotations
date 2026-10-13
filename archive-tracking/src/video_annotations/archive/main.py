import cv2
import numpy as np

# --- Configuration ---
VIDEO_PATH = "src/video_annotations/data/video.mp4"  # Path to your video file
OUTPUT_WIDTH = 600  # Desired width of flattened board view
OUTPUT_HEIGHT = 600  # Desired height of flattened board view

# Global state for mouse callback
selected_points = []


def select_corners_event(event, x, y, flags, param):
    """Mouse callback to record 4 points on click."""
    global selected_points
    if event == cv2.EVENT_LBUTTONDOWN:
        if len(selected_points) < 4:
            selected_points.append((x, y))


def order_points(pts):
    """
    Orders points in canonical order:
    [top-left, top-right, bottom-right, bottom-left]
    """
    pts = np.array(pts, dtype="float32")
    rect = np.zeros((4, 2), dtype="float32")

    # Top-left has smallest sum, bottom-right has largest sum
    s = pts.sum(axis=1)
    rect[0] = pts[np.argmin(s)]
    rect[2] = pts[np.argmax(s)]

    # Top-right has smallest difference, bottom-left has largest difference
    diff = np.diff(pts, axis=1)
    rect[1] = pts[np.argmin(diff)]
    rect[3] = pts[np.argmax(diff)]

    return rect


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

    # Setup interactive selection window
    window_name = "Select 4 Corners (Top-Left, Top-Right, Bottom-Right, Bottom-Left) - Press ENTER"
    cv2.namedWindow(window_name)
    cv2.setMouseCallback(window_name, select_corners_event)

    print("\n--- INSTRUCTIONS ---")
    print("1. Click the 4 corners of the board in the window.")
    print("2. Press 'r' to reset points if you make a mistake.")
    print("3. Press ENTER or SPACE once 4 points are selected to begin processing.\n")

    # Step 1: Interactive Point Selection
    while True:
        display_frame = first_frame.copy()

        # Draw selected points and connecting lines
        for i, pt in enumerate(selected_points):
            cv2.circle(display_frame, pt, 6, (0, 0, 255), -1)
            cv2.putText(
                display_frame,
                f"P{i + 1}",
                (pt[0] + 8, pt[1] - 8),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (0, 255, 0),
                2,
            )

        if len(selected_points) > 1:
            for i in range(len(selected_points) - 1):
                cv2.line(
                    display_frame,
                    selected_points[i],
                    selected_points[i + 1],
                    (255, 0, 0),
                    2,
                )
        if len(selected_points) == 4:
            cv2.line(
                display_frame, selected_points[3], selected_points[0], (255, 0, 0), 2
            )

        cv2.imshow(window_name, display_frame)
        key = cv2.waitKey(20) & 0xFF

        if key == ord("r"):
            selected_points = []
            print("Points reset.")
        elif key in [13, 32]:  # Enter or Space
            if len(selected_points) == 4:
                break
            else:
                print("Please select exactly 4 points before proceeding.")
        elif key == 27:  # ESC
            cap.release()
            cv2.destroyAllWindows()
            return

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

    # Compute Homography Matrix H
    H, _ = cv2.findHomography(src_pts, dst_pts)

    # Step 3: Process Video Stream
    print("Processing video... Press 'q' to stop.")
    cap.set(cv2.CAP_PROP_POS_FRAMES, 0)  # Rewind to start of video

    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break

        # Apply Homography Warp to flatten the board
        warped = cv2.warpPerspective(frame, H, (OUTPUT_WIDTH, OUTPUT_HEIGHT))

        # Draw selected region outline on original frame
        pts_int = src_pts.astype(np.int32).reshape((-1, 1, 2))
        cv2.polylines(frame, [pts_int], isClosed=True, color=(0, 255, 0), thickness=2)

        # Show original frame and top-down warped view
        cv2.imshow("Original Video (Annotated Region)", frame)
        cv2.imshow("Top-Down Board View (Homography)", warped)

        if cv2.waitKey(25) & 0xFF == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
