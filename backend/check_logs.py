from firebase_admin import credentials, initialize_app, firestore
import firebase_admin
import os
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
json_path = os.path.join(BASE_DIR, "serviceAccountKey.json.json")

print("Using credentials:", json_path)
if not firebase_admin._apps:
    cred = credentials.Certificate(json_path)
    initialize_app(cred)

db = firestore.client()

print("Fetching latest 10 logs from 'logs' collection...")
try:
    docs = db.collection('logs').order_by('time', direction=firestore.Query.DESCENDING).limit(10).stream()
    for d in docs:
        print(d.id, d.to_dict())
except Exception as e:
    print('Error fetching logs:', e)
