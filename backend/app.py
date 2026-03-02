import cv2
import os
from datetime import datetime
import firebase_admin
from firebase_admin import credentials, firestore
from deepface import DeepFace

# 🔥 Firebase Init
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
json_path = os.path.join(BASE_DIR, "serviceAccountKey.json.json")
print("JSON PATH EXISTS:", os.path.exists(json_path))
cred = credentials.Certificate(json_path)
if not firebase_admin._apps:
    firebase_admin.initialize_app(cred)
db = firestore.client()

print("✅ Firebase initialized successfully!")

# 🧪 ONE-TIME FIRESTORE CONNECTION TEST
try:
    db.collection("logs").add({
        "person": "TEST",
        "status": "CONNECTED",
        "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    })
    print("🔗 Firestore test log created")
except Exception as e:
    print(f"⚠️ Firestore test failed: {e}")

# 🧪 CHECK DATABASE
print("Database path:", os.path.join(BASE_DIR, "database"))
print("Database files:", os.listdir(os.path.join(BASE_DIR, "database")))

# 🎥 Start Camera
cap = cv2.VideoCapture(0)
print("🎥 GuardianEye camera started...")

frame_count = 0
last_text = "Scanning..."
last_color = (255, 255, 0)
last_logged_name = ""
last_box = None  # stores (x, y, w, h) of last detected face

while True:
    ret, frame = cap.read()
    if not ret:
        break

    frame = cv2.resize(frame, (640, 480))
    frame_count += 1

    # 🧠 Run AI every 5 frames (for demo smoothness)
    if frame_count % 5 == 0:
        try:
            result = DeepFace.find(
                img_path=frame,
                db_path=os.path.join(BASE_DIR, "database"),
                enforce_detection=False,
                model_name="VGG-Face",
                detector_backend="opencv",
                distance_metric="cosine"
            )

            if len(result[0]) > 0:

                best_match = result[0].iloc[0]
                name = os.path.basename(best_match["identity"]).split(".")[0]

                x = int(best_match["target_x"])
                y = int(best_match["target_y"])
                w = int(best_match["target_w"])
                h = int(best_match["target_h"])

                last_box = (x, y, w, h)
                last_text = f"Authorized: {name}"
                last_color = (0, 255, 0)

                # ☁️ Log only once per person
                if last_logged_name != name:
                    db.collection("logs").add({
                        "person": name,
                        "status": "Authorized",
                        "time": datetime.now().strftime("%H:%M:%S")
                    })
                    last_logged_name = name

            else:
                last_box = None
                last_text = "🚨 Unknown Person"
                last_color = (0, 0, 255)

                # 🌙 Night high-priority alert
                hour = datetime.now().hour
                status = "HIGH ALERT" if (23 <= hour or hour < 5) else "Alert"

                if last_logged_name != "Unknown":
                    db.collection("logs").add({
                        "person": "Unknown",
                        "status": status,
                        "time": datetime.now().strftime("%H:%M:%S")
                    })
                    last_logged_name = "Unknown"

        except Exception as e:
            print("Error:", e)

    # ⭐ ALWAYS DISPLAY LAST RESULT
    cv2.putText(frame, last_text, (30, 50),
                cv2.FONT_HERSHEY_SIMPLEX, 1, last_color, 2)

    # 🔲 draw last detected box and name if available
    if last_box is not None:
        bx, by, bw, bh = last_box
        cv2.rectangle(frame, (bx, by), (bx + bw, by + bh), last_color, 2)
        cv2.putText(frame, last_text, (bx, by - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.9, last_color, 2)

    cv2.imshow("GuardianEye", frame)

    if cv2.waitKey(1) == 27:
        break

cap.release()
cv2.destroyAllWindows()