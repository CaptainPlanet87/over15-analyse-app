# ⚽ Over 1.5 Analyse App

Eine kleine Analyse-App für Fußballspiele, die mithilfe von Reglern im Frontend automatisch Prompts für eine KI generiert.  
Ziel: Spiele finden, die besonders wahrscheinlich **Over 1.5 Tore** haben.

---

## 🚀 Features
- Streamlit-Weboberfläche mit Reglern und Checkboxen
- Automatische Generierung von Prompts im Hintergrund
- Saubere Projektstruktur (data/, utils/, prompts/, tests/, docs/)
- Erweiterbar für echte Datenquellen und KI-Anbindung

---

## 📂 Projektstruktur
over15-analyse-app/ ├── app.py # Haupt-App ├── requirements.txt # Python-Abhängigkeiten ├── data/ # Daten (raw/processed) ├── prompts/ # Prompt-Vorlagen ├── utils/ # Hilfsfunktionen ├── tests/ # Tests └── docs/ # Dokumentation


---

## ⚙️ Installation
1. Repository klonen oder herunterladen  
2. Abhängigkeiten installieren:
   ```bash
   pip install -r requirements.txt

streamlit run app.py

---
GitHub Token: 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