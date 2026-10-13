import cv2
import numpy as np


def process_abs_diff(video_path: str, target_frame_num: int, ref_frame_num: int = 1):
    cap = cv2.VideoCapture(video_path)

    if not cap.isOpened():
        print(f"Error: Could not open video at '{video_path}'")
        return

    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    print(f"Total frames in video: {total_frames}")

    if (
        max(target_frame_num, ref_frame_num) > total_frames
        or min(target_frame_num, ref_frame_num) < 1
    ):
        print(f"Error: Frame numbers must be between 1 and {total_frames}.")
        cap.release()
        return

    ref_frame = None
    target_frame = None
    current_frame_idx = 0

    # Retrieve both the reference frame and target frame
    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break

        current_frame_idx += 1

        if current_frame_idx == ref_frame_num:
            ref_frame = frame.copy()

        if current_frame_idx == target_frame_num:
            target_frame = frame.copy()

        # Stop once both frames are retrieved
        if ref_frame is not None and target_frame is not None:
            break

    cap.release()

    if ref_frame is None or target_frame is None:
        print("Error: Could not retrieve the specified frames.")
        return

    # --- Convert to Grayscale & Apply Gaussian Blur ---
    # Convert frames to grayscale to compute intensity differences
    gray_ref = cv2.cvtColor(ref_frame, cv2.COLOR_BGR2GRAY)
    gray_target = cv2.cvtColor(target_frame, cv2.COLOR_BGR2GRAY)

    # Blur reduces high-frequency noise that causes false contours
    gray_ref = cv2.GaussianBlur(gray_ref, (21, 21), 0)
    gray_target = cv2.GaussianBlur(gray_target, (21, 21), 0)

    # --- Absolute Difference & Thresholding ---
    # Compute absolute difference between target frame and reference frame
    frame_delta = cv2.absdiff(gray_ref, gray_target)

    # Threshold the difference image (pixel delta > 25 becomes foreground)
    _, thresh = cv2.threshold(frame_delta, 25, 255, cv2.THRESH_BINARY)

    # Dilate thresholded image to fill in holes and join close regions
    thresh = cv2.dilate(thresh, None, iterations=2)

    # --- Find and Draw Contours ---
    contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    annotated_frame = target_frame.copy()

    # Draw all contours in Green (BGR: (0, 255, 0)) with line thickness 2
    cv2.drawContours(annotated_frame, contours, -1, (0, 255, 0), 2)

    print(
        f"Processed Frame {target_frame_num} relative to Reference Frame {ref_frame_num}."
    )
    print(f"Detected {len(contours)} contours.")

    # Display results
    cv2.imshow("Reference Frame", ref_frame)
    cv2.imshow("Target Frame", target_frame)
    cv2.imshow("Absolute Difference", frame_delta)
    cv2.imshow("Thresholded Difference Mask", thresh)
    cv2.imshow("Target Frame with Contours", annotated_frame)

    print("Press any key on the displayed window to exit...")
    cv2.waitKey(0)
    cv2.destroyAllWindows()


if __name__ == "__main__":
    VIDEO_PATH = "src/video_annotations/data/video.mp4"  # Path to your video file
    target_input = input("Enter the target frame number: ").strip()
    ref_input = input(
        "Enter the reference frame number (press Enter to default to frame 1): "
    ).strip()

    try:
        target_num = int(target_input)
        ref_num = int(ref_input) if ref_input else 1
        process_abs_diff(VIDEO_PATH, target_num, ref_num)
    except ValueError:
        print("Error: Please enter valid integers for frame numbers.")
