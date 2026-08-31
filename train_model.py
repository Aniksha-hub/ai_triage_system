import pandas as pd
import pickle
import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np

from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.naive_bayes import MultinomialNB
from sklearn.metrics import accuracy_score, confusion_matrix, classification_report, roc_curve, auc
from sklearn.preprocessing import label_binarize

# -----------------------------
# 1. LOAD DATASETS
# -----------------------------
df = pd.read_csv("Symptom2Disease.csv")

if "Unnamed: 0" in df.columns:
    df = df.drop(columns=["Unnamed: 0"])

df.columns = ["disease", "text"]

# Severity Dataset
try:
    severity_df = pd.read_csv("Symptom-severity.csv")
    severity_df['Symptom'] = severity_df['Symptom'].str.replace('_', ' ').str.lower().str.strip()
    severity_weights = dict(zip(severity_df['Symptom'], severity_df['weight']))
    print("✅ Symptom-severity dataset loaded successfully!")
except FileNotFoundError:
    print("⚠️ Warning: Symptom-severity.csv not found.")
    severity_weights = {}

# -----------------------------
# 2. TRAIN-TEST SPLIT
# -----------------------------
X = df["text"]
y = df["disease"]

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)

# -----------------------------
# 3. DEFINE MODELS
# -----------------------------
lr_pipeline = Pipeline([
    ("tfidf", TfidfVectorizer(stop_words='english', max_features=5000)),
    ("lr", LogisticRegression(max_iter=1000))
])

nb_pipeline = Pipeline([
    ("tfidf", TfidfVectorizer(stop_words='english', max_features=5000)),
    ("nb", MultinomialNB())
])

# -----------------------------
# 4. TRAIN MODELS
# -----------------------------
print("\n🚀 Training Logistic Regression...")
lr_pipeline.fit(X_train, y_train)

print("🚀 Training Naive Bayes...")
nb_pipeline.fit(X_train, y_train)

# -----------------------------
# 5. MODEL COMPARISON
# -----------------------------
lr_pred = lr_pipeline.predict(X_test)
nb_pred = nb_pipeline.predict(X_test)

lr_acc = accuracy_score(y_test, lr_pred)
nb_acc = accuracy_score(y_test, nb_pred)

print("\n📊 Model Comparison:")
print(f"Logistic Regression Accuracy: {round(lr_acc*100,2)}%")
print(f"Naive Bayes Accuracy: {round(nb_acc*100,2)}%")

# Choose best model
model_pipeline = lr_pipeline if lr_acc > nb_acc else nb_pipeline
print(f"\n🏆 Selected Best Model: {'Logistic Regression' if lr_acc > nb_acc else 'Naive Bayes'}")

# -----------------------------
# 6. EVALUATION
# -----------------------------
y_pred = model_pipeline.predict(X_test)

print(f"\n✅ Final Model Accuracy: {round(accuracy_score(y_test, y_pred)*100,2)}%")

print("\n📊 Classification Report:\n")
print(classification_report(y_test, y_pred))

# Confusion Matrix
cm = confusion_matrix(y_test, y_pred)
labels = sorted(list(set(y_test)))

plt.figure(figsize=(12,8))
sns.heatmap(cm, cmap='Blues', xticklabels=labels, yticklabels=labels)
plt.title("Confusion Matrix")
plt.xlabel("Predicted")
plt.ylabel("Actual")
plt.xticks(rotation=90)
plt.tight_layout()
plt.show()

# -----------------------------
# 7. ROC CURVE (MULTI-CLASS)
# -----------------------------
print("\n📈 Generating ROC Curve...")

# Binarize labels
classes = list(set(y))
y_test_bin = label_binarize(y_test, classes=classes)

# Get probabilities
y_score = model_pipeline.predict_proba(X_test)

plt.figure(figsize=(10,8))

for i in range(len(classes)):
    fpr, tpr, _ = roc_curve(y_test_bin[:, i], y_score[:, i])
    roc_auc = auc(fpr, tpr)
    plt.plot(fpr, tpr, label=f"{classes[i]} (AUC = {roc_auc:.2f})")

plt.plot([0,1], [0,1], 'k--')
plt.title("Multi-class ROC Curve")
plt.xlabel("False Positive Rate")
plt.ylabel("True Positive Rate")
plt.legend(loc="best", fontsize=8)
plt.tight_layout()
plt.show()

# -----------------------------
# 8. RISK CALCULATION
# -----------------------------
def calculate_risk_score(text):
    if not text:
        return 0
    
    text = text.lower()
    total_weight = 0
    found_symptoms = 0
    
    for symptom, weight in severity_weights.items():
        if symptom in text:
            total_weight += weight
            found_symptoms += 1
            
    if found_symptoms == 0:
        return 15
    
    score = (total_weight / 15) * 100
    return min(int(score), 100)

# -----------------------------
# 9. SAVE MODEL
# -----------------------------
package = {
    "model": model_pipeline,
    "severity_weights": severity_weights
}

with open("model.pkl", "wb") as f:
    pickle.dump(package, f)

print("\n🎯 Model saved successfully!")

# -----------------------------
# 10. TEST SYSTEM
# -----------------------------
sample_text = "I have severe chest pain and vomiting"

predicted_disease = model_pipeline.predict([sample_text])[0]
risk = calculate_risk_score(sample_text)

print("\n--- 🔍 Test Result ---")
print(f"Input: {sample_text}")
print(f"Predicted Disease: {predicted_disease}")
print(f"Risk Score: {risk}%")