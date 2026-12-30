"""All inputs use RGB. The webcam converts its BGR frames before calling scan."""

from dataclasses import dataclass
from datetime import datetime
from threading import Lock

import cv2
import face_recognition as fr
import numpy as np
from PIL import Image, ImageOps
from sklearn.metrics.pairwise import euclidean_distances

# Streamlit tabs share dlib's model. Only one tab may use its working memory at a time.
model_lock = Lock()


def read_photo(file):
    try:
        with Image.open(file) as image:
            if min(image.size) < 60:
                raise ValueError("Choose a larger, clearer photo.")
            if image.width * image.height > 24000000:
                raise ValueError("Choose a photo of 24 megapixels or less.")
            # Apply the phone's rotation before turning the picture into an array of RGB pixels.
            return np.array(ImageOps.exif_transpose(image).convert("RGB"))
    except (OSError, Image.DecompressionBombError) as error:
        raise ValueError("Please choose a readable JPG or PNG image.") from error


def resize(rgb, limit=840):
    # Scale both sides by the same amount so faces keep their shape.
    height, width = rgb.shape[:2]
    if max(width, height) <= limit:
        return np.ascontiguousarray(rgb)
    scale = limit / max(width, height)
    return cv2.resize(rgb, (max(1, round(width * scale)), max(1, round(height * scale))))


def detect(rgb):
    # HOG locates each face. ResNet then describes each crop with 128 numbers.
    # A box is (top, right, bottom, left). Sort by its left edge to match the photo order.
    with model_lock:
        boxes = sorted(fr.face_locations(rgb, model="hog"), key=lambda box: box[3])
        return list(zip(boxes, fr.face_encodings(rgb, boxes)))


def enroll(rgb):
    # A reference portrait must contain exactly one clear face.
    image = resize(rgb)
    gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
    if min(gray.shape) < 160 or not 45 <= gray.mean() <= 225:
        raise ValueError("Use a larger portrait with even lighting.")
    # A blurred portrait has few sharp edges, so its Laplacian varies very little.
    if cv2.Laplacian(gray, cv2.CV_64F).var() < 18:
        raise ValueError("The portrait looks blurred. Hold still and try again.")
    faces = detect(image)
    if len(faces) != 1:
        raise ValueError(f"Found {len(faces)} faces. Use a portrait of one student.")
    return faces[0][1]


def nearest(faces, vector, threshold):
    """Find the shortest Euclidean distance. An empty roster cannot match."""
    if not faces:
        return None, None
    # Each stored face is (roll, name, vector). Compare only the 128 numbers in each vector.
    references = np.array([face[2] for face in faces])
    # Compare one new face with all stored faces. This gives one distance per student.
    distances = euclidean_distances(references, vector.reshape(1, 128)).ravel()
    # argmin gives the position of the smallest distance. Use it to find the student.
    best = int(np.argmin(distances))
    distance = float(distances[best])
    # Even the closest student can be too far away. Keep the distance for the screen.
    if distance > threshold:
        return None, distance
    return faces[best], distance


@dataclass
class Result:
    # One result supplies both the label on the photo and the details beside it.
    name: str
    status: str
    distance: float | None
    box: tuple = ()


def draw(image, box, result):
    top, right, bottom, left = box
    color = (69, 240, 182) if result.status != "Unknown" else (255, 192, 79)
    cv2.rectangle(image, (left, top), (right, bottom), color, 2)
    # Keep the caption inside the frame, even for the rightmost face.
    text = result.name[:18]
    font = cv2.FONT_HERSHEY_DUPLEX
    width = cv2.getTextSize(text, font, 0.57, 1)[0][0] + 18
    x = max(0, min(left, image.shape[1] - width))
    y = max(0, min(bottom, image.shape[0] - 29))
    cv2.rectangle(image, (x, y), (x + width, y + 29), color, -1)
    cv2.putText(image, text, (x + 8, y + 20), font, 0.57, (14, 28, 54), 1, cv2.LINE_AA)


def scan(rgb, register, lesson, threshold=0.52, cooldown=30, *, live=False):
    """Use the same attendance rules for the webcam, upload and demo."""
    # Smaller frames reduce the work for a running webcam. Draw labels on a copy.
    image = resize(rgb, 560 if live else 840).copy()
    now = datetime.now()
    faces = register.faces()
    results = []
    for box, vector in detect(image):
        match, distance = nearest(faces, vector, threshold)
        # An unknown face still gets a label. Only a recognised roll reaches mark().
        if match is None:
            result = Result("Unknown", "Unknown", distance)
        else:
            roll, name, _ = match
            status = register.mark(roll, lesson, now, distance, cooldown)
            result = Result(name, status, distance)
        result.box = box
        draw(image, box, result)
        results.append(result)
    return image, results
