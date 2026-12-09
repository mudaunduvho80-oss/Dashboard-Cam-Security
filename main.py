
# ========================================
# DASHBOARD CAM
# ========================================

import os
import threading
import cv2
import mediapipe as mp
import requests

from flask import Flask, send_from_directory
from datetime import datetime

from mediapipe.tasks import python
from mediapipe.tasks.python import vision


# ========================================
# PROJECT FOLDERS
# ========================================

BASE_DIR = os.path.dirname(
    os.path.abspath(__file__)
)

WEBSITE_DIR = os.path.join(
    BASE_DIR,
    "Website_Security"
)


# ========================================
# FLASK WEBSITE
# ========================================

app = Flask(__name__)


# ========================================
# WEBSITE ROUTES
# ========================================

@app.route("/")
def home():
    return send_from_directory(
        WEBSITE_DIR,
        "index.html"
    )


@app.route("/style.css")
def style():
    return send_from_directory(
        WEBSITE_DIR,
        "style.css"
    )


@app.route("/script.js")
def script():
    return send_from_directory(
        WEBSITE_DIR,
        "script.js"
    )


@app.route("/Home.mp4")
def background_video():
    return send_from_directory(
        WEBSITE_DIR,
        "Home.mp4"
    )


@app.route("/logo.jpeg")
def logo():
    return send_from_directory(
        WEBSITE_DIR,
        "logo.jpeg"
    )


@app.route("/alarm.mp3")
def alarm_sound():
    return send_from_directory(
        WEBSITE_DIR,
        "alarm.mp3"
    )


@app.route("/alert.jpg")
def alert_image():
    return send_from_directory(
        BASE_DIR,
        "alert.jpg"
    )


# ========================================
# ALERT API
# ========================================

@app.route("/api/alert")
def alert_information():

    alert_file = os.path.join(
        BASE_DIR,
        "alert.txt"
    )

    if not os.path.exists(alert_file):
        return {
            "alert": False
        }

    alert_time = ""
    latitude = ""
    longitude = ""
    maps_link = ""

    try:
        with open(
            alert_file,
            "r",
            encoding="utf-8"
        ) as file:

            lines = file.readlines()

    except Exception as error:

        print(
            "Could not read alert file:",
            error
        )

        return {
            "alert": False
        }

    for line in lines:

        if line.startswith("Time:"):

            alert_time = line.replace(
                "Time:",
                ""
            ).strip()

        elif line.startswith("Latitude:"):

            latitude = line.replace(
                "Latitude:",
                ""
            ).strip()

        elif line.startswith("Longitude:"):

            longitude = line.replace(
                "Longitude:",
                ""
            ).strip()

        elif line.startswith("Google Maps:"):

            maps_link = line.replace(
                "Google Maps:",
                ""
            ).strip()

    return {
        "alert": True,
        "time": alert_time,
        "latitude": latitude,
        "longitude": longitude,
        "maps": maps_link
    }


# ========================================
# LOCATION
# ========================================

def get_location():

    response = requests.get(
        "http://ip-api.com/json/",
        timeout=5
    )

    data = response.json()

    if data.get("status") == "success":

        latitude = data["lat"]
        longitude = data["lon"]

        maps_link = (
            f"https://www.google.com/maps?q="
            f"{latitude},{longitude}"
        )

        return (
            latitude,
            longitude,
            maps_link
        )

    return (
        None,
        None,
        None
    )


# ========================================
# MEDIAPIPE HAND DETECTION
# ========================================

def camera_detection():

    MODEL_PATH = os.path.join(
        BASE_DIR,
        "models",
        "hand_landmarker.task"
    )

    # Check whether the model exists

    if not os.path.exists(MODEL_PATH):

        print("ERROR: MediaPipe model not found.")
        return

    # Open the camera

    camera = cv2.VideoCapture(1)

    if not camera.isOpened():

        print(
            "Camera unavailable. "
            "Website will continue running."
        )

        camera.release()
        return

    print("Camera started.")
    print("Show an open palm to create an alert.")

    # Configure MediaPipe

    base_options = python.BaseOptions(
        model_asset_path=MODEL_PATH
    )

    options = vision.HandLandmarkerOptions(
        base_options=base_options,
        running_mode=vision.RunningMode.VIDEO,
        num_hands=1
    )

    detector = vision.HandLandmarker.create_from_options(
        options
    )

    timestamp = 0
    alert_sent = False

    # Detect whether running on Render

    is_render = bool(
        os.environ.get("RENDER")
    )

    try:

        while True:

            success, frame = camera.read()

            if not success:

                print(
                    "ERROR: Could not read camera frame."
                )

                break

            frame = cv2.flip(
                frame,
                1
            )

            rgb = cv2.cvtColor(
                frame,
                cv2.COLOR_BGR2RGB
            )

            image = mp.Image(
                image_format=mp.ImageFormat.SRGB,
                data=rgb
            )

            timestamp += 1

            result = detector.detect_for_video(
                image,
                timestamp
            )

            # ========================================
            # OPEN PALM DETECTION
            # ========================================

            open_palm_detected = False

            if result.hand_landmarks:

                hand = result.hand_landmarks[0]

                index = hand[8].y < hand[6].y

                middle = hand[12].y < hand[10].y

                ring = hand[16].y < hand[14].y

                pinky = hand[20].y < hand[18].y

                if (
                    index
                    and middle
                    and ring
                    and pinky
                ):

                    open_palm_detected = True

                    if not is_render:

                        cv2.putText(
                            frame,
                            "OPEN PALM DETECTED!",
                            (30, 60),
                            cv2.FONT_HERSHEY_SIMPLEX,
                            1,
                            (0, 0, 255),
                            3
                        )

            # ========================================
            # CREATE ALERT
            # ========================================

            if open_palm_detected:

                if not alert_sent:

                    alert_time = datetime.now().strftime(
                        "%Y-%m-%d %H:%M:%S"
                    )

                    try:

                        latitude, longitude, maps_link = (
                            get_location()
                        )

                    except Exception as error:

                        print(
                            "Location error:",
                            error
                        )

                        latitude = None
                        longitude = None
                        maps_link = None

                    # Save alert image

                    alert_picture = os.path.join(
                        BASE_DIR,
                        "alert.jpg"
                    )

                    cv2.imwrite(
                        alert_picture,
                        frame
                    )

                    # Save alert information

                    alert_file = os.path.join(
                        BASE_DIR,
                        "alert.txt"
                    )

                    with open(
                        alert_file,
                        "w",
                        encoding="utf-8"
                    ) as file:

                        file.write(
                            "ALERT: Open Palm Detected\n"
                        )

                        file.write(
                            f"Time: {alert_time}\n"
                        )

                        if latitude is not None:

                            file.write(
                                f"Latitude: {latitude}\n"
                            )

                            file.write(
                                f"Longitude: {longitude}\n"
                            )

                            file.write(
                                f"Google Maps: {maps_link}\n"
                            )

                        else:

                            file.write(
                                "Location: Could not be found\n"
                            )

                    # Display alert information

                    print()
                    print("================================")
                    print("        OPEN PALM ALERT")
                    print("================================")

                    print(
                        "Time:",
                        alert_time
                    )

                    if latitude is not None:

                        print(
                            "Latitude:",
                            latitude
                        )

                        print(
                            "Longitude:",
                            longitude
                        )

                        print(
                            "Google Maps:",
                            maps_link
                        )

                    else:

                        print(
                            "Location could not be found"
                        )

                    print(
                        "Picture saved as: alert.jpg"
                    )

                    print(
                        "Alert information saved as: alert.txt"
                    )

                    print("================================")

                    alert_sent = True

            else:

                alert_sent = False

            # ========================================
            # LOCAL CAMERA DISPLAY
            # ========================================

            # Desktop preview is only used locally.
            # Render does not support desktop windows.

            if not is_render:

                cv2.imshow(
                    "Dashboard Cam",
                    frame
                )

                if cv2.waitKey(1) & 0xFF == ord("q"):

                    break

    except Exception as error:

        print(
            "Camera detection error:",
            error
        )

    finally:

        camera.release()

        if not is_render:
            cv2.destroyAllWindows()

        detector.close()

        print("Camera detection stopped.")


# ========================================
# START APPLICATION
# ========================================

if __name__ == "__main__":

    print()
    print("================================")
    print("       DASHBOARD CAM WEBSITE")
    print("================================")

    # Start camera detection separately.
    # If no camera is available, Flask still runs.

    camera_thread = threading.Thread(
        target=camera_detection,
        daemon=True
    )

    camera_thread.start()

    # Get Render port

    port = int(
        os.environ.get("PORT", 10000)
    )

    print(
        "Starting Flask on port:",
        port
    )

    # Start Flask

    app.run(
        host="0.0.0.0",
        port=port,
        debug=False,
        use_reloader=False
    )
