# detection/ml/model.py

import numpy as np
import tensorflow as tf
from PIL import Image
import os
import json
from django.conf import settings


# ── Class names path ─────────────────────────────────────
_CLASS_NAMES_PATH = os.path.join(os.path.dirname(__file__), 'class_names.json')


# ── Disease information for your 3 classes ───────────────
DISEASE_INFO = {
    'Healthy': {
        'rec': (
            'Your plant looks perfectly healthy! '
            'Continue regular watering, fertilizing, and monitor '
            'for early signs of disease. Ensure good air circulation '
            'and avoid overwatering.'
        ),
        'severity': 'None',
        'color': '#52b788',
    },
    'Powdery': {
        'rec': (
            'Powdery Mildew detected. Apply sulfur-based or potassium '
            'bicarbonate fungicide immediately. Improve air circulation '
            'around the plant. Avoid overhead watering and reduce excess '
            'nitrogen fertilization. Remove heavily infected leaves and '
            'dispose of them away from the garden.'
        ),
        'severity': 'Medium',
        'color': '#f4a261',
    },
    'Rust': {
        'rec': (
            'Rust fungal infection detected. Remove and destroy all '
            'infected leaves immediately to prevent spread. Apply '
            'copper-based or sulfur fungicide as soon as possible. '
            'Avoid wetting foliage during watering. Ensure good air '
            'circulation between plants. Monitor remaining plants closely.'
        ),
        'severity': 'High',
        'color': '#e76f51',
    },
}


# ── Globals ──────────────────────────────────────────────
_model       = None
_class_names = None


# ── Load class names ─────────────────────────────────────
def get_class_names():
    global _class_names
    if _class_names is not None:
        return _class_names

    if os.path.exists(_CLASS_NAMES_PATH):
        with open(_CLASS_NAMES_PATH, 'r') as f:
            data = json.load(f)
        # data is {index: class_name} e.g. {"0": "Healthy", "1": "Powdery", "2": "Rust"}
        _class_names = [data[str(i)] for i in range(len(data))]
        print(f"✅ Loaded {len(_class_names)} class names: {_class_names}")
    else:
        # Fallback to your 3 trained classes
        _class_names = ['Healthy', 'Powdery', 'Rust']
        print(f"⚠️  class_names.json not found. Using fallback: {_class_names}")

    return _class_names


# ── Load model ───────────────────────────────────────────
def load_model():
    global _model
    if _model is not None:
        return _model

    model_path = str(settings.MODEL_PATH)

    if os.path.exists(model_path):
        try:
            _model = tf.keras.models.load_model(model_path)
            print(f"✅ Model loaded from: {model_path}")
        except Exception as e:
            print(f"❌ Failed to load model: {e}")
            _model = None
    else:
        print(f"⚠️  No model found at: {model_path}")
        print(f"   Running in DEMO mode with random predictions.")

    return _model


# ── Preprocess image ─────────────────────────────────────
def preprocess_image(image_path):
    img = Image.open(image_path).convert('RGB')
    img = img.resize((224, 224))
    arr = np.array(img, dtype=np.float32) / 255.0
    return np.expand_dims(arr, axis=0)


# ── Get disease info ─────────────────────────────────────
def get_disease_info(class_name):
    # Direct match first
    for key, info in DISEASE_INFO.items():
        if key.lower() == class_name.lower():
            return info

    # Partial match fallback
    for key, info in DISEASE_INFO.items():
        if key.lower() in class_name.lower():
            return info

    return {
        'rec': (
            'Monitor your plant closely. Consult a local agricultural '
            'expert for specific diagnosis and treatment advice.'
        ),
        'severity': 'Unknown',
        'color': '#adb5bd',
    }


# ── Parse class name ─────────────────────────────────────
def parse_class_name(class_name):
    # Handle PlantVillage format: Apple___Apple_scab
    if '___' in class_name:
        parts   = class_name.split('___')
        plant   = parts[0].replace('_', ' ').strip()
        disease = parts[1].replace('_', ' ').strip()
    else:
        # Simple format: Healthy, Powdery, Rust
        plant   = 'Plant'
        disease = class_name.strip()

    return plant, disease


# ── Main prediction function ─────────────────────────────
def predict_disease(image_path):
    model       = load_model()
    class_names = get_class_names()
    img_array   = preprocess_image(image_path)

    if model is not None:
        # Real prediction
        preds         = model.predict(img_array, verbose=0)
        predicted_idx = int(np.argmax(preds[0]))
        confidence    = float(preds[0][predicted_idx]) * 100

        # Top 3 predictions
        top3_idx = np.argsort(preds[0])[::-1][:3]
        top3 = []
        for i in top3_idx:
            name = class_names[i] if i < len(class_names) else f'Class {i}'
            top3.append({
                'class':      name,
                'confidence': round(float(preds[0][i]) * 100, 1),
            })

    else:
        # Demo mode — random prediction
        import random
        predicted_idx = random.randint(0, len(class_names) - 1)
        confidence    = random.uniform(72, 96)

        top3 = []
        remaining = 100 - confidence
        for i, name in enumerate(class_names):
            if i == predicted_idx:
                top3.append({'class': name, 'confidence': round(confidence, 1)})
            else:
                c = round(random.uniform(1, remaining / 2), 1)
                top3.append({'class': name, 'confidence': c})

        top3 = sorted(top3, key=lambda x: x['confidence'], reverse=True)

    # Get class name safely
    if predicted_idx < len(class_names):
        class_name = class_names[predicted_idx]
    else:
        class_name = 'Unknown'

    plant_name, disease_name = parse_class_name(class_name)
    is_healthy               = class_name.lower() == 'healthy' or 'healthy' in class_name.lower()
    info                     = get_disease_info(class_name)

    return {
        'plant_name':      plant_name,
        'disease_name':    disease_name,
        'confidence':      round(confidence, 2),
        'is_healthy':      is_healthy,
        'recommendations': info['rec'],
        'severity':        info['severity'],
        'color':           info['color'],
        'top3':            top3,
        'demo_mode':       model is None,
        'raw_class':       class_name,
    }