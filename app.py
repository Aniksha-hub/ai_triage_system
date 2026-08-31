import streamlit as st
from database import (
    add_patient,
    add_medical_history,
    add_appointment,
    patients,
    medical_history
)
from pdf_generator import generate_pdf
from model import predict_risk, predict_disease
import hashlib
from datetime import datetime, timedelta

# -----------------------------
# PAGE CONFIG
# -----------------------------
st.set_page_config(page_title="AI Triage System", page_icon="🩺", layout="wide")

# -----------------------------
# SESSION STATE
# -----------------------------
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
    st.session_state.patient_id = None
    st.session_state.patient_info = None

# -----------------------------
# CSS
# -----------------------------
st.markdown("""
<style>
.card {
    padding: 20px;
    border-radius: 15px;
    background-color: white;
    box-shadow: 0px 4px 12px rgba(0,0,0,0.1);
    margin-bottom: 20px;
}
.stApp {
    background-color: #f5f7fa;
}
</style>
""", unsafe_allow_html=True)

# -----------------------------
# HEADER
# -----------------------------
st.title("🩺 AI Smart Appointment & Triage System")
st.write("---")

# -----------------------------
# SMART SCHEDULING FUNCTION
# -----------------------------
def get_next_valid_slot(hours_to_add):
    now = datetime.now() + timedelta(hours=hours_to_add)

    morning_start = now.replace(hour=10, minute=0)
    morning_end = now.replace(hour=14, minute=0)

    evening_start = now.replace(hour=18, minute=0)
    evening_end = now.replace(hour=22, minute=0)

    if morning_start <= now <= morning_end:
        return now
    elif evening_start <= now <= evening_end:
        return now
    elif now < morning_start:
        return morning_start
    elif morning_end < now < evening_start:
        return evening_start
    else:
        next_day = now + timedelta(days=1)
        return next_day.replace(hour=10, minute=0)

# -----------------------------
# MENU
# -----------------------------
if st.session_state.logged_in:
    menu = st.sidebar.selectbox("Menu", ["Dashboard", "Help & FAQ"])
else:
    menu = st.sidebar.selectbox("Menu", ["Register", "Login", "Help & FAQ"])

# -----------------------------
# REGISTER
# -----------------------------
if menu == "Register":

    st.markdown("<div class='card'>", unsafe_allow_html=True)

    st.subheader("📝 Patient Registration")

    name = st.text_input("Full Name")
    age = st.number_input("Age", 1, 120)
    gender = st.selectbox("Gender", ["Male", "Female", "Other"])
    contact = st.text_input("Contact Number")

    st.subheader("🔐 Password")
    password = st.text_input("Password", type="password")
    confirm_password = st.text_input("Confirm Password", type="password")

    st.subheader("📜 Medical History")
    past_diseases = st.text_input("Past Diseases (comma separated)")
    allergies = st.text_input("Allergies (comma separated)")
    medications = st.text_input("Medications (comma separated)")

    if st.button("Register"):

        if not name or not password:
            st.warning("Fill all required fields")

        elif password != confirm_password:
            st.error("Passwords do not match")

        else:
            patient_id = add_patient(name, age, gender, contact, password)

            add_medical_history(
                patient_id,
                past_diseases.split(",") if past_diseases else [],
                allergies.split(",") if allergies else [],
                medications.split(",") if medications else []
            )

            st.success(f"Registered! Your ID: {patient_id}")

    st.markdown("</div>", unsafe_allow_html=True)

# -----------------------------
# LOGIN
# -----------------------------
elif menu == "Login":

    st.markdown("<div class='card'>", unsafe_allow_html=True)

    name = st.text_input("Name")
    password = st.text_input("Password", type="password")

    if st.button("Login"):

        hashed = hashlib.sha256(password.encode()).hexdigest()

        user = patients.find_one({
            "name": name,
            "password": hashed
        })

        if user:
            st.session_state.logged_in = True
            st.session_state.patient_id = user["patient_id"]
            st.session_state.patient_info = user
            st.success("Login success")
            st.rerun()
        else:
            st.error("Invalid credentials")

    st.markdown("</div>", unsafe_allow_html=True)

# -----------------------------
# DASHBOARD
# -----------------------------
elif menu == "Dashboard":

    st.sidebar.success(f"Logged in as {st.session_state.patient_id}")

    if st.sidebar.button("Logout"):
        st.session_state.logged_in = False
        st.rerun()

    patient = st.session_state.patient_info

    # ------------------ PATIENT DETAILS ------------------
    st.subheader("👤 Patient Details")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown(f"**Name:** {patient.get('name', '')}")
        st.markdown(f"**Patient ID:** {patient.get('patient_id', '')}")
        st.markdown(f"**Age:** {patient.get('age', '')}")

    with col2:
        st.markdown(f"**Gender:** {patient.get('gender', '')}")
        st.markdown(f"**Contact:** {patient.get('contact', '')}")

    created_at = patient.get("created_at")
    if created_at:
        try:
            formatted = created_at.strftime("%d %b %Y, %I:%M %p")
            st.markdown(f"**Registered On:** {formatted}")
        except:
            st.markdown(f"**Registered On:** {created_at}")

    st.divider()

    # ------------------ MEDICAL HISTORY ------------------
    history = medical_history.find_one({"patient_id": patient["patient_id"]})

    st.subheader("📜 Medical History")

    if history:
        col1, col2 = st.columns(2)

        with col1:
            st.markdown("**🩺 Past Diseases:**")
            for d in history.get("past_diseases", []):
                st.write(f"• {d.capitalize()}")

        with col2:
            st.markdown("**⚠ Allergies:**")
            allergies = history.get("allergies", [])
            if allergies and allergies[0] != "NA":
                for a in allergies:
                    st.write(f"• {a}")
            else:
                st.write("• None")

        st.markdown("**💊 Medications:**")
        for m in history.get("medications", []):
            st.write(f"• {m}")
    else:
        st.info("No medical history available")

    st.divider()

    # ------------------ SYMPTOMS ------------------
    st.subheader("💬 Enter Symptoms")
    symptom_text = st.text_area("Describe symptoms")

    if st.button("Analyze & Book Appointment"):
        if symptom_text:
            # 1. DEFINE THE VARIABLES HERE
            # This calls the AI model to predict the disease name
            disease = predict_disease(symptom_text) 
            
            # This calls the weight-based logic for the score
            risk = predict_risk(symptom_text)

            # 2. TRIAGE LOGIC (Using the risk score)
            if risk >= 85:
                level, color, hours = "High", "red", 1
                rec = "🚨 EMERGENCY: Immediate care required."
            elif risk >= 60:
                level, color, hours = "Medium", "orange", 4
                rec = "⚠️ URGENT: Consultation recommended within 4-6 hours."
            elif risk >= 30:
                level, color, hours = "Low", "blue", 24
                rec = "🟡 SCHEDULED: Appointment within 24 hours."
            else:
                level, color, hours = "Low", "green", 72
                rec = "✅ ROUTINE: Monitor symptoms and rest."

        appointment_time = get_next_valid_slot(hours)

        date_str = appointment_time.strftime("%Y-%m-%d")
        time_str = appointment_time.strftime("%I:%M %p")

        add_appointment(patient["patient_id"], "N/A", risk, level)

        st.success("✅ Appointment Booked Successfully")

        # ------------------ RESULT ------------------
        # --- UPDATE THE DISPLAY SECTION IN app.py ---
        st.markdown("### 🧾 Clinical Triage Report")
        
        col_res1, col_res2 = st.columns(2)
        with col_res1:
            st.metric(label="Risk Score", value=f"{risk}%")
            st.progress(int(risk))
        with col_res2:
            st.markdown(f"**Suspected Condition:** `{disease}`")
            st.markdown(f"**Priority Level:** :{color}[{level}]")

        st.info(f"**Action Plan:** {rec}")
        st.write(f"📅 **Confirmed Slot:** {date_str} at {time_str}")
        # PDF
        filename = f"{patient['patient_id']}_report.pdf"

        generate_pdf(
            filename,
            patient,
            {"risk": risk, "risk_level": level, "recommendation": rec},
            {"date": date_str, "time": time_str}
        )

        with open(filename, "rb") as f:
            st.download_button("📄 Download Report", f, filename)

# -----------------------------
elif menu == "Help & FAQ":

    st.markdown("<div class='card'>", unsafe_allow_html=True)

    st.subheader("❓ Help & FAQ")

    # ------------------ INFO BOX ------------------
    st.info("🏥 **Hospital Timings:** 10:00 AM – 2:00 PM | 6:00 PM – 10:00 PM")

    st.write("---")

    # ------------------ FAQ STYLE ------------------
    st.markdown("### 📌 Frequently Asked Questions")

    # FAQ 1
    with st.expander("🧠 What is this AI Smart Triage System?"):
        st.write("""
        This system analyzes your symptoms using Machine Learning and assigns a **risk score**.
        Based on severity, it automatically schedules an appointment.
        """)

    # FAQ 2
    with st.expander("📋 How do I use this system?"):
        st.write("""
        1. Register your account  
        2. Login to dashboard  
        3. Enter your symptoms  
        4. Get risk analysis + appointment instantly  
        """)

    # FAQ 3
    with st.expander("⚠ How is risk level calculated?"):
        st.write("""
        The system uses a trained Random Forest model to evaluate symptoms.
        
        • Low Risk → Safe  
        • Medium Risk → Needs consultation  
        • High Risk → Immediate attention  
        """)

    # FAQ 4
    with st.expander("📊 What does risk score mean?"):
        st.write("""
        Risk score ranges from **0 to 100**.
        
        • 0–30 → Low  
        • 31–69 → Medium  
        • 70–100 → High  
        """)

    # FAQ 5
    with st.expander("📅 How are appointments scheduled?"):
        st.write("""
        Appointments are automatically assigned based on:
        
        • Your risk level  
        • Hospital availability  
        
        ⏰ Timings:
        - Morning: 10 AM – 2 PM  
        - Evening: 6 PM – 10 PM  
        """)

    # FAQ 6
    with st.expander("⏳ Can I reschedule my appointment?"):
        st.write("""
        Currently, appointments are auto-assigned.
        Future versions will include rescheduling options.
        """)

    # FAQ 7
    with st.expander("🔒 Is my data safe?"):
        st.write("""
        Yes. Your data is stored securely in a database.
        Passwords are encrypted using hashing.
        """)

    # FAQ 8
    with st.expander("📄 Can I download my medical report?"):
        st.write("""
        Yes. After analysis, you can download a **PDF report**
        containing:
        • Risk score  
        • Risk level  
        • Recommendation  
        • Appointment details  
        """)

    # FAQ 9
    with st.expander("💊 Does this replace a doctor?"):
        st.write("""
        ❌ No. This is only a **support system**.
        
        It helps prioritize patients, but a doctor’s consultation
        is always required for diagnosis.
        """)

    # FAQ 10
    with st.expander("🚑 What if I have severe symptoms?"):
        st.write("""
        If you experience severe symptoms:
        
        • Chest pain  
        • Difficulty breathing  
        • Unconsciousness  
        
        👉 Seek emergency care immediately.
        """)

    # FAQ 11
    with st.expander("📱 Can I use this on mobile?"):
        st.write("""
        Yes, the system is compatible with mobile browsers.
        Best experience is on desktop.
        """)

    st.write("---")

    # ------------------ CONTACT / SUPPORT ------------------
    st.markdown("### 📞 Need Help?")

    col1, col2 = st.columns(2)

    with col1:
        st.success("📧 Email Support\nsupport@aitriage.com")

    with col2:
        st.success("📱 Phone Support\n+91 98765 43210")

    st.markdown("</div>", unsafe_allow_html=True)