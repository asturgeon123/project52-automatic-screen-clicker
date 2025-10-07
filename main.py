import pyautogui
import mss
import pytesseract
from time import sleep
import cv2
import numpy as np

# --- Configuration ---
# List of words to search for on the screen
WORDS_TO_FIND = ["play", "Next"]

# Time to wait in seconds after each successful click
SLEEP_DURATION = 5

# Time to display the bounding box window in milliseconds (e.g., 3000ms = 3s)
DISPLAY_DURATION_MS = 3000

MONITOR_NUMBER = 1

# Set the path to the Tesseract executable
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

def find_and_click_words():
    """
    Captures screenshots, finds all specified words, displays them,
    and then clicks on each one sequentially.
    """
    print("Capturing screen...")
    with mss.mss() as sct:
        # Get information about all monitors (excluding the combined "all monitors" virtual screen)
        monitors = sct.monitors[1:]
    

        for monitor_number, monitor in enumerate(monitors, 1):
            # Capture a single monitor
            print(monitor_number)
            if monitor_number != MONITOR_NUMBER:
                break
            
            # Capture a screenshot of the current monitor
            sct_img = sct.grab(monitor)

            # Convert the MSS screenshot to an OpenCV BGR image
            img_np = np.array(sct_img)
            img_cv = cv2.cvtColor(img_np, cv2.COLOR_BGRA2BGR)

            # Use pytesseract to get detailed information about the text on the screen
            try:
                data = pytesseract.image_to_data(img_cv, output_type=pytesseract.Output.DICT, lang='eng', config='--psm 11')
                print(data)
            except pytesseract.TesseractNotFoundError:
                print("Tesseract Error: Tesseract is not installed or not in your PATH.")
                print("Please make sure the path is correct:", pytesseract.pytesseract.tesseract_cmd)
                return

            n_boxes = len(data['level'])
            click_queue = [] # A list to store the coordinates and info of words to be clicked

            # First, draw boxes for all detected words for context
            for i in range(n_boxes):
                # Only consider boxes with a confidence score > 30
                if int(data['conf'][i]) > 30:
                    (x, y, w, h) = (data['left'][i], data['top'][i], data['width'][i], data['height'][i])
                    # Draw a green bounding box around any detected word
                    cv2.rectangle(img_cv, (x, y), (x + w, y + h), (0, 250, 0), 2)

            # Second, find target words and add them to the click queue
            for i in range(n_boxes):
                detected_text = data['text'][i].lower().strip()
                for word_to_find in WORDS_TO_FIND:
                    if word_to_find.lower() == detected_text:
                        (x, y, w, h) = (data['left'][i], data['top'][i], data['width'][i], data['height'][i])

                        # Draw a thicker, red box to highlight the target word
                        cv2.rectangle(img_cv, (x, y), (x + w, y + h), (0, 0, 255), 3)

                        # Calculate the absolute screen coordinates for clicking
                        center_x = monitor['left'] + x + w // 2
                        center_y = monitor['top'] + y + h // 2

                        # Add the word's info to our click queue
                        click_queue.append({
                            "word": word_to_find,
                            "monitor": monitor_number,
                            "coords": (center_x, center_y)
                        })
                        break

            # If any target words were found, display the visual feedback
            if click_queue:
                window_name = f'Screen Capture (Monitor {monitor_number}) - Targets found: {len(click_queue)}'
                cv2.imshow(window_name, img_cv)
                cv2.moveWindow(window_name, monitor["left"], monitor["top"])
                cv2.waitKey(DISPLAY_DURATION_MS)
                cv2.destroyAllWindows()

                # Process the click queue: click on each found word
                print(f"Found {len(click_queue)} target(s). Clicking each one...")
                for item in click_queue:
                    print(f"Clicking on '{item['word']}' on monitor {item['monitor']} at {item['coords']}")
                    pyautogui.moveTo(item['coords'][0], item['coords'][1], duration=0.25)
                    pyautogui.click()
                    sleep(0.5)
            else:
                # Provide feedback if no words were found on this monitor
                print(f"No target words found on monitor {monitor_number}.")

if __name__ == "__main__":
    print("Starting automatic screen clicker. Press Ctrl+C to stop.")
    try:
        while True:
            find_and_click_words()
            # This sleep is now ALWAYS executed, preventing the script from getting stuck.
            print(f"Scan complete. Waiting {SLEEP_DURATION} second before next scan...")
            sleep(SLEEP_DURATION)
    except KeyboardInterrupt:
        print("\nScript stopped by user.")