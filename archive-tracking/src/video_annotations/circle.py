import cv2
import numpy as np


def extract_circles(image_path, output_path="circles_output.png"):
    # 1. Load the image
    img = cv2.imread(image_path)
    if img is None:
        raise FileNotFoundError(f"Image not found at path: {image_path}")

    # 2. Convert to grayscale and apply Gaussian blur to reduce noise
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    blurred = cv2.GaussianBlur(gray, (9, 9), 2)

    # 3. Detect circles using Hough Circle Transform
    # Parameters:
    # - dp: Inverse ratio of accumulator resolution (1 = same resolution as original image)
    # - minDist: Minimum distance between detected centers of circles
    # - param1: Higher threshold for Canny edge detector
    # - param2: Accumulator threshold for circle centers (lower = more circles detected, higher = fewer false positives)
    # - minRadius: Minimum circle radius in pixels
    # - maxRadius: Maximum circle radius in pixels
    print("checking for circles")
    circles = cv2.HoughCircles(
        blurred,
        cv2.HOUGH_GRADIENT,
        dp=1.2,
        minDist=30,
        param1=50,
        param2=30,
        minRadius=100,
        maxRadius=200,
    )
    print(len(circles))
    if circles is not None:
        # Option A: Convert to signed integers upfront
        circles = np.int32(np.around(circles))

        for i, (x, y, r) in enumerate(circles[0, :]):
            # Safely compute slice bounds using signed values
            x_min, x_max = max(0, x - r), min(img.shape[1], x + r)
            y_min, y_max = max(0, y - r), min(img.shape[0], y + r)

            cropped_circle = img[y_min:y_max, x_min:x_max]

            # Guard against zero-size slices just in case
            if cropped_circle.size == 0:
                continue

            # Draw overlays on original image
            cv2.circle(img, (x, y), r, (0, 255, 0), 2)
            cv2.circle(img, (x, y), 2, (0, 0, 255), 3)

            # cv2.imwrite(f"circle_{i + 1}.png", cropped_circle)

        # Save result image showing all detected circles
        cv2.imwrite(output_path, img)
        print(
            f"Successfully detected {len(circles[0])} circle(s). Saved to {output_path}"
        )
    else:
        print("No circles detected.")


# Example usage:
IMG_PATH = "src/video_annotations/data/image.jpg"
extract_circles(IMG_PATH)
