import os
import cv2
import shutil
import json
import numpy as np
from tensorflow.keras.models import load_model
from ultralytics import YOLO

# ---- Load models ----
yolo_model = YOLO("/Users/passionboy/Documents/devaplate/devaplate/models/sk.pt")
char_model = load_model("/Users/passionboy/Desktop/devaplate_project/new.h5")

with open("/Users/passionboy/Desktop/untitled folder/character_mapping.json", "r") as f:
    mappings = json.load(f)
decoded = {int(k): v for k, v in mappings["decoded"].items()}


def run_pipeline(image_path):
    # ---- Detect plate ----
    img = cv2.imread(image_path)
    results = yolo_model.predict(source=img, save=False)
    cropped_plates = []
    original = img.copy()

    for r in results:
        boxes = r.boxes
        for box in boxes:
            x1, y1, x2, y2 = map(int, box.xyxy[0])
            plate = original[y1:y2, x1:x2]
            cropped_plates.append(plate)

    if not cropped_plates:
        return "No plate detected"

    # Save first cropped plate
    os.makedirs("media/temp_plate", exist_ok=True)
    cv2.imwrite("media/temp_plate/plate.png", cropped_plates[0])

    # ---- Preprocess plate for characters ----
    img = cropped_plates[0]
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)[1]
    numlabels, labels, stats, centroids = cv2.connectedComponentsWithStats(
        thresh, 4, cv2.CV_32S
    )

    if os.path.exists("media/image_component"):
        shutil.rmtree("media/image_component")
    os.mkdir("media/image_component")

    components = []
    for i in range(1, numlabels):
        x, y, w, h, area = (
            stats[i, cv2.CC_STAT_LEFT],
            stats[i, cv2.CC_STAT_TOP],
            stats[i, cv2.CC_STAT_WIDTH],
            stats[i, cv2.CC_STAT_HEIGHT],
            stats[i, cv2.CC_STAT_AREA],
        )
        if 4000 <= area <= 190000:  # filter valid components
            cropped_box = img[y : y + h, x : x + w]
            components.append(
                {
                    "x": x,
                    "y": y,
                    "w": w,
                    "h": h,
                    "area": area,
                    "image": cropped_box,
                    "x_center": x + w // 2,
                    "y_center": y + h // 2,
                }
            )

    if not components:
        return "No valid characters detected"

    # ---- Improved row grouping ----
    components.sort(key=lambda c: c["y_center"])
    rows = []
    current_row = [components[0]]
    row_threshold = np.median([c["h"] for c in components]) * 0.7

    for comp in components[1:]:
        prev_y = np.mean([c["y_center"] for c in current_row])
        if abs(comp["y_center"] - prev_y) <= row_threshold:
            current_row.append(comp)  # same row
        else:
            current_row.sort(key=lambda c: c["x_center"])
            rows.append(current_row)
            current_row = [comp]

    # Append last row
    current_row.sort(key=lambda c: c["x_center"])
    rows.append(current_row)

    # Sort rows top-to-bottom
    rows.sort(key=lambda row: np.mean([c["y_center"] for c in row]))

    # ---- Save characters in order ----
    idx = 1
    ordered_components = []
    for row in rows:
        for comp in row:
            ordered_components.append(comp)
            cv2.imwrite(
                os.path.join("media/image_component", f"component_{idx}.png"),
                comp["image"],
            )
            idx += 1

    # ---- Debug visualization (row + index) ----
    debug_img = img.copy()
    colors = [(0, 255, 0), (255, 0, 0), (0, 0, 255), (255, 165, 0)]
    for row_idx, row in enumerate(rows):
        color = colors[row_idx % len(colors)]
        for idx, comp in enumerate(row, 1):
            x, y, w, h = comp["x"], comp["y"], comp["w"], comp["h"]
            cv2.rectangle(debug_img, (x, y), (x + w, y + h), color, 2)
            cv2.putText(
                debug_img,
                f"{row_idx+1}.{idx}",
                (x, y - 10),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                color,
                2,
            )

    cv2.imwrite("media/plate_with_order.png", debug_img)

    # ---- Recognize characters ----
    predicted_chars = []
    ignore_chars = {"l", "bg"}
    components_path = "media/image_component"

    for filename in sorted(
        os.listdir(components_path),
        key=lambda x: int(x.split("_")[1].split(".")[0]),
    ):
        filepath = os.path.join(components_path, filename)
        im = cv2.imread(filepath)
        if im is None:
            continue
        im = cv2.resize(im, (32, 32))
        im = np.expand_dims(im, axis=0)
        preds = char_model.predict(im)
        class_idx = np.argmax(preds, axis=1)[0]
        confidence = np.max(preds, axis=1)[0]
        if confidence <= 0.9:
            predicted_chars.append("NA")
        else:
            char = decoded[class_idx]
            predicted_chars.append(char if char not in ignore_chars else "NA")

    final_sequence = "".join([c for c in predicted_chars if c != "NA"])
    return final_sequence if final_sequence else "No valid characters"
