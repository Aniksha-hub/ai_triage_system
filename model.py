import pandas as pd
import pickle

# 1. Load the Hybrid Package (Model + Weights)
try:
    with open("model.pkl", "rb") as f:
        package = pickle.load(f)
        model = package["model"]
        # We use the weights saved during training for consistency
        symptom_weights = package["severity_weights"]
except FileNotFoundError:
    raise Exception("❌ model.pkl not found! Run train_model.py first.")

def predict_disease(text):
    if not text or text.strip() == "":
        return "Unknown"
    # model was extracted from the package above
    return model.predict([text])[0]

def predict_risk(symptom_text):
    if not symptom_text or symptom_text.strip() == "":
        return 0

    text = symptom_text.lower()
    
    # RULE 1: If the word 'severe' is mentioned, it's High Risk
    if "severe" in text:
        return 95

    total_score = 0
    detected_count = 0
    max_weight_found = 0

    # Check for symptoms
    for symptom, weight in symptom_weights.items():
        # Clean symptom for matching (e.g., 'chest_pain' -> 'chest pain')
        clean_symptom = symptom.replace("_", " ")
        
        if clean_symptom in text or symptom in text:
            total_score += weight
            detected_count += 1
            if weight > max_weight_found:
                max_weight_found = weight

    # RULE 2: If any detected symptom has a weight of 7 or more, it's High Risk
    if max_weight_found >= 7:
        return 95

    # Fallback if no keywords found
    if detected_count == 0:
        return min(len(symptom_text.split()) * 5, 20) 

    # Standard weighted calculation
    risk_percentage = (total_score / (detected_count * 7)) * 100
    return round(min(risk_percentage, 100), 2)