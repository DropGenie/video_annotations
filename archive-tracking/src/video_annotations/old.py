import cv2
import numpy as np


# Compute Sobel gradient magnitude (highlights structural edges, less sensitive to uniform lighting shifts)
def get_gradient_magnitude(gray):
    grad_x = cv2.Sobel(gray, cv2.CV_32F, 1, 0, ksize=3)
    grad_y = cv2.Sobel(gray, cv2.CV_32F, 0, 1, ksize=3)
    mag = cv2.magnitude(grad_x, grad_y)
    return cv2.normalize(mag, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)


def show_image(winname, mat):
    """Creates a resizable window automatically and displays the image."""
    cv2.namedWindow(winname, cv2.WINDOW_NORMAL)
    cv2.imshow(winname, mat)


def get_frame_by_number(cap, frame_number):
    """Sets video position and reads the frame at the given frame index."""
    cap.set(cv2.CAP_PROP_POS_FRAMES, frame_number)
    ret, frame = cap.read()
    return ret, frame


def compute_median_background(video_path, num_frames=50):
    """
    Reads the first `num_frames` of a video and computes the
    median background image across those frames.
    """
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise IOError(f"Cannot open video file {video_path}")

    frames = []

    for _ in range(num_frames):
        ret, frame = cap.read()
        if not ret:
            break

        # Convert to grayscale immediately to conserve memory
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        frames.append(gray)

    cap.release()

    if not frames:
        raise ValueError("No frames could be read from the video.")

    # Convert list of 2D images to a 3D NumPy array: shape (num_frames, height, width)
    stack = np.stack(frames, axis=0)

    # Compute pixel-wise median along axis 0 and convert back to uint8
    median_background = np.median(stack, axis=0).astype(np.uint8)

    return median_background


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
    try:
        # f1_idx = int(input(f"Enter frame number for Frame 1 [0-{total_frames - 1}]: "))
        # f2_idx = int(input(f"Enter frame number for Frame 2 [0-{total_frames - 1}]: "))
        f2_idx = 4070
    except ValueError:
        print("Invalid input. Please enter integer frame numbers.")
        cap.release()
        return

    frame1 = compute_median_background(videoPath, num_frames=20)

    # Extract requested frames
    # ret1, frame1 = get_frame_by_number(cap, f1_idx)
    ret2, frame2 = get_frame_by_number(cap, f2_idx)

    cap.release()

    # if not ret1 or not ret2:
    #     print("Error reading frame(s). Check if frame numbers are within valid range.")
    #     return

    # Convert frames to Grayscale for difference analysis
    # gray1 = cv2.cvtColor(frame1, cv2.COLOR_BGR2GRAY)
    gray2 = cv2.cvtColor(frame2, cv2.COLOR_BGR2GRAY)

    # Filter out anything that has a pixel value of above "X" (ie. we just want to get the droplets, grids, etc.)
    # upperThresholdVal = 200  # grayscale value of the background electrode
    # _, filter1 = cv2.threshold(frame1, upperThresholdVal, 0, cv2.THRESH_TOZERO_INV)
    # _, filter2 = cv2.threshold(gray2, upperThresholdVal, 0, cv2.THRESH_TOZERO_INV)

    # Smooth sharp high-contrast grid edges on both images
    val = 15
    blur1 = cv2.GaussianBlur(frame1, (val, val), 0)
    gray2 = cv2.GaussianBlur(gray2, (val, val), 0)

    blur1 = get_gradient_magnitude(blur1)
    gray2 = get_gradient_magnitude(gray2)

    # Compute absolute difference
    diff = cv2.absdiff(blur1, gray2)
    # diff = cv2.subtract(blur1, gray2)
    # diff = cv2.subtract(gray2, blur1)

    # Thresholding to accentuate changes/motion
    thresholdVal = 15
    _, thresh = cv2.threshold(
        diff, thresholdVal, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU
    )

    # Display frames and differences
    # show_image("frame 1", frame1)
    show_image("frame 2", frame2)
    show_image("thresh", thresh)
    # show_image("filter 1", filter1)
    # show_image("filter 2", filter2)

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
