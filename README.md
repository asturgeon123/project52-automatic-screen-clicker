# Auto Word Clicker

## Description

Auto Word Clicker is a Python-based automation script that scans a specific monitor for predefined words and automatically clicks on them. It uses Optical Character Recognition (OCR) to detect text on the screen, highlights the target words it finds, and then sequentially clicks on their locations.

This tool is useful for automating repetitive tasks that involve clicking on specific text-based buttons or links.

## Features

-   **Multi-Monitor Support**: Can be configured to scan a specific monitor for text.
-   **OCR-Based Text Detection**: Uses Tesseract-OCR to read text directly from the screen.
-   **Configurable Word List**: Easily define a list of words to search for.
-   **Visual Feedback**: Displays a window showing the screen capture with all detected text in green boxes and target words in red boxes before clicking.
-   **Customizable Delays**: Set custom wait times between scans and after clicks to control the script's speed.
-   **Click Queue System**: Intelligently finds all target words in one scan and clicks them sequentially.

## How It Works

The script operates in a continuous loop with the following steps:

1.  **Capture Screen**: Takes a screenshot of the configured monitor.
2.  **Process Image**: Converts the screenshot into a format that the OCR engine can read.
3.  **Recognize Text**: Uses `pytesseract` to perform OCR on the image, identifying all text and its coordinates.
4.  **Find Target Words**: Compares the detected text against a predefined list of target words.
5.  **Visualize and Click**:
    *   If target words are found, it displays a window highlighting the words.
    *   It then moves the mouse to the center of each found word and performs a click.
6.  **Wait**: The script pauses for a configurable duration before starting a new scan.

## Setup and Installation

Follow these instructions to set up and run the Auto Word Clicker on your system.

### **1. Prerequisites**

-   **Python 3.x**: Ensure you have Python installed. You can download it from [python.org](https://www.python.org/).
-   **Tesseract-OCR Engine**: This script depends on Google's Tesseract-OCR engine.

### **2. Install Tesseract-OCR**

The `pytesseract` library is a Python wrapper for the Tesseract-OCR engine, which must be installed separately.

-   **Windows**:
    1.  Download the Tesseract installer from the official UB Mannheim repository, which provides unofficial binaries.
    2.  Run the installer. It is recommended to install it in the default location (`C:\Program Files\Tesseract-OCR`).
    3.  During installation, make sure to include the language data for English (`eng`).
    4.  The script is pre-configured for the default installation path. If you install Tesseract elsewhere, you **must** update this line in the script with your path:
        ```python
        pytesseract.pytesseract.tesseract_cmd = r'C:\Your\Path\To\Tesseract-OCR\tesseract.exe'
        ```

### **3. Set Up the Project**

1.  **Create a Project Folder**: Create a new folder for the project and navigate into it.

2.  **Create a Virtual Environment** (Recommended):
    ```bash
    python -m venv venv
    ```

3.  **Activate the Virtual Environment**:
    -   On Windows: `venv\Scripts\activate`
    -   On macOS/Linux: `source venv/bin/activate`

4.  **Install Dependencies**:
    -   Create a file named `requirements.txt` in your project folder and paste the content from the `requirements.txt` section above.
    -   Install all the necessary libraries using pip:
        ```bash
        pip install -r requirements.txt
        ```

### **4. Configure the Script**

Before running, open the script and adjust the configuration variables at the top to fit your needs:

-   `WORDS_TO_FIND`: A list of strings you want the script to find and click. The search is case-insensitive.
    ```python
    WORDS_TO_FIND = ["play", "Next", "Continue"]
    ```
-   `SLEEP_DURATION`: The number of seconds to wait after a full scan-and-click cycle is complete.
    ```python
    SLEEP_DURATION = 5
    ```
-   `DISPLAY_DURATION_MS`: The time in milliseconds to show the visual feedback window before clicking.
    ```python
    DISPLAY_DURATION_MS = 3000
    ```
-   `MONITOR_NUMBER`: The monitor you want the script to scan. `1` is the primary monitor, `2` is the second, and so on.
    ```python
    MONITOR_NUMBER = 1
    ```
-   `pytesseract.pytesseract.tesseract_cmd`: As mentioned, ensure this path is correct if you did not install Tesseract to its default location.

### **5. Run the Script**

Execute the script from your terminal:

```bash
python your_script_name.py
```

The script will start scanning the screen. To stop the script, press `Ctrl+C` in the terminal.

## Important Notes

-   **Permissions**: The script uses `pyautogui` to control your mouse, which may require you to grant accessibility or security permissions in your operating system.
-   **Supervision**: This is an automation tool that takes control of your mouse. Do not leave it running unsupervised, as it could perform unintended actions. Always be prepared to stop it with `Ctrl+C`.
-   **OCR Accuracy**: The accuracy of text detection depends heavily on screen resolution, font clarity, and colors. Results may vary, and the script might not always find the words you are looking for.