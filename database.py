from pymongo import MongoClient
from datetime import datetime
import uuid

# -----------------------------
# CONNECT TO MONGODB
# -----------------------------
client = MongoClient("mongodb://localhost:27017/")
db = client["AI_triage_System"]

patients = db["patients"]
appointments = db["appointments"]
medical_history = db["medical_history"]

# -----------------------------
# GENERATE UNIQUE IDs
# -----------------------------
def generate_id(prefix):
    return f"{prefix}_{str(uuid.uuid4())[:6]}"

# -----------------------------
# INSERT PATIENT
# -----------------------------
import hashlib

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def add_patient(name, age, gender, contact, password):
    patient_id = generate_id("P")

    patient_data = {
        "patient_id": patient_id,
        "name": name,
        "age": age,
        "gender": gender,
        "contact": contact,
        "password": hash_password(password),  # 🔐 hashed
        "created_at": datetime.now()
    }

    patients.insert_one(patient_data)
    return patient_id

# -----------------------------
# ADD MEDICAL HISTORY
# -----------------------------
def add_medical_history(patient_id, diseases, allergies, medications):
    history_data = {
        "history_id": generate_id("H"),
        "patient_id": patient_id,
        "past_diseases": diseases,
        "allergies": allergies,
        "medications": medications,
        "last_updated": datetime.now()
    }

    medical_history.insert_one(history_data)

# -----------------------------
# ADD APPOINTMENT
# -----------------------------
def add_appointment(patient_id, disease, risk, risk_level):
    appointment_data = {
        "appointment_id": generate_id("A"),
        "patient_id": patient_id,
        "disease": disease,
        "risk_score": risk,
        "risk_level": risk_level,
        "appointment_date": datetime.now(),
        "status": "Pending"
    }

    appointments.insert_one(appointment_data)

# -----------------------------
# FETCH DATA (FOR DASHBOARD)
# -----------------------------
def get_all_patients():
    return list(patients.find())

def get_all_appointments():
    return list(appointments.find())