import cv2
import numpy as np


def show_image(winname, mat):
    """Creates a resizable window automatically and displays the image."""
    cv2.namedWindow(winname, cv2.WINDOW_NORMAL)
    cv2.imshow(winname, mat)


def get_frame_by_number(cap, frame_number):
    """Sets video position and reads the frame at the given frame index."""
    cap.set(cv2.CAP_PROP_POS_FRAMES, frame_number)
    ret, frame = cap.read()
    return ret, frame


# --- Processing Functions ---


def grayscale(frame):
    frame = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    return "Grayscale", frame


def blur(frame):
    """Computes the absolute difference between two frames."""
    val = 15
    frame = cv2.GaussianBlur(frame, (val, val), 0)
    return "Blur", frame


def otsu_threshold(frame):
    """Computes the absolute difference between two frames."""
    val = 15
    optimal_threshold, frame = cv2.threshold(
        frame, val, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU
    )
    return "Otsu Threshold", frame


def erode(frame):
    # Erode to eliminate isolated grid edge pixels
    val = 3
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (val, val))
    frame = cv2.erode(frame, kernel, iterations=2)
    return "Erode", frame


def dilate(frame):
    val = 7
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (val, val))
    # Dilate to restore object shape
    frame = cv2.dilate(frame, kernel, iterations=2)
    return "Dilate", frame


# ----------------------------


def main(videoPath):
    cap = cv2.VideoCapture(videoPath)
    if not cap.isOpened():
        print(f"Error: Could not open video file '{videoPath}'")
        return

    # Total frames available in the video
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    print(
        f"Video loaded successfully. Total frames: {total_frames} (0 to {total_frames - 1})"
    )

    # Ask user for frame inputs
    f1_idx = 1
    f2_idx = 3500

    # Extract requested frames
    ret1, frame1 = get_frame_by_number(cap, f1_idx)
    ret2, frame2 = get_frame_by_number(cap, f2_idx)
    cap.release()

    if not ret1 or not ret2:
        print("Error: Could not fetch the requested frames.")
        return

    # Display original input frames
    # show_image("Frame 1", frame1)
    # show_image("Frame 2", frame2)

    # --- Processing Pipeline ---
    pipeline = [
        grayscale,
        otsu_threshold,
        erode,
        dilate,
    ]

    for process_func in pipeline:
        win_name, frame2 = process_func(frame2)
        show_image(win_name, frame2)

    # ---------------------------

    print("Press 'Esc' on any display window to close.")
    while True:
        # Wait 50ms for a key press and mask with 0xFF for standard ASCII comparison
        key = cv2.waitKey(50) & 0xFF

        # 27 is the ASCII keycode for the 'Esc' key
        if key == 27:
            break

    cv2.destroyAllWindows()


if __name__ == "__main__":
    VIDEO_PATH = "src/video_annotations/data/video.mp4"  # Path to your video file
    main(VIDEO_PATH)
