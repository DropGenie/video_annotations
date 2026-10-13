import cv2

# Path to your image file
image_path = "src/video_annotations/data/image.jpg"  # Path to your video file

# 1. Load the image directly as grayscale (0 to 255)
gray_img = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)

if gray_img is None:
    print(f"Error: Could not load image at '{image_path}'")
    exit()

# Create a copy for displaying overlay text without modifying the raw image matrix
display_img = gray_img.copy()


def check_pixel_value(event, x, y, flags, param):
    global display_img

    # Trigger on mouse movement (change to EVENT_LBUTTONDOWN for click-only)
    if event == cv2.EVENT_MOUSEMOVE:
        # Get exact grayscale intensity at coordinates (y=row, x=column)
        intensity = gray_img[y, x]

        # Reset display image copy
        display_img = gray_img.copy()

        # Overlay coordinate and grayscale value text on the display image
        text = f"X:{x} Y:{y} | Gray Value: {intensity}"
        cv2.putText(
            display_img,
            text,
            (15, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (255,),
            2,
            cv2.LINE_AA,
        )

        # Also print to terminal
        print(f"\rPosition: ({x:4d}, {y:4d}) | Grayscale Value: {intensity:3d}", end="")


# 2. Setup OpenCV window and bind mouse callback function
cv2.namedWindow("Grayscale Inspector", cv2.WINDOW_AUTOSIZE)
cv2.setMouseCallback("Grayscale Inspector", check_pixel_value)

print("Hover over the image to inspect grayscale values. Press 'Esc' to exit.\n")

# 3. Interactive display loop
while True:
    cv2.imshow("Grayscale Inspector", display_img)

    # Exit loop when 'Esc' (ASCII 27) is pressed
    if cv2.waitKey(20) & 0xFF == 27:
        break

cv2.destroyAllWindows()
