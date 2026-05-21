# detection/ml/train.py

import os
import json
import numpy as np
import tensorflow as tf
from tensorflow.keras.applications import MobileNetV2
from tensorflow.keras.layers import Dense, GlobalAveragePooling2D, Dropout, BatchNormalization
from tensorflow.keras.models import Model
from tensorflow.keras.preprocessing.image import ImageDataGenerator
from tensorflow.keras.callbacks import ModelCheckpoint, EarlyStopping, ReduceLROnPlateau
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

# ── Config ──────────────────────────────────────────
IMAGE_SIZE    = (224, 224)
BATCH_SIZE    = 16        # reduced to avoid memory issues
EPOCHS_PHASE1 = 20
EPOCHS_PHASE2 = 10
DATASET_PATH  = 'PlantVillage_Fixed'
MODEL_SAVE    = 'detection/ml/plant_disease_model.h5'
CLASSES_SAVE  = 'detection/ml/class_names.json'


def build_model(num_classes):
    print(f"🔧 Building model with {num_classes} output classes...")
    base = MobileNetV2(
        input_shape=(224, 224, 3),
        include_top=False,
        weights='imagenet'
    )
    base.trainable = False

    x   = base.output
    x   = GlobalAveragePooling2D()(x)
    x   = BatchNormalization()(x)
    x   = Dense(256, activation='relu')(x)
    x   = Dropout(0.4)(x)
    x   = Dense(128, activation='relu')(x)
    x   = Dropout(0.3)(x)
    out = Dense(num_classes, activation='softmax')(x)  # ← uses actual num_classes

    return Model(inputs=base.input, outputs=out), base


def get_generators():
    train_aug = ImageDataGenerator(
        rescale=1./255,
        rotation_range=30,
        width_shift_range=0.2,
        height_shift_range=0.2,
        shear_range=0.2,
        zoom_range=0.2,
        horizontal_flip=True,
        vertical_flip=True,
        brightness_range=[0.8, 1.2],
        fill_mode='nearest',
        validation_split=0.2
    )
    val_aug = ImageDataGenerator(
        rescale=1./255,
        validation_split=0.2
    )

    train_gen = train_aug.flow_from_directory(
        DATASET_PATH,
        target_size=IMAGE_SIZE,
        batch_size=BATCH_SIZE,
        class_mode='categorical',
        subset='training',
        shuffle=True
    )
    val_gen = val_aug.flow_from_directory(
        DATASET_PATH,
        target_size=IMAGE_SIZE,
        batch_size=BATCH_SIZE,
        class_mode='categorical',
        subset='validation',
        shuffle=False
    )
    return train_gen, val_gen


def plot_history(history, phase):
    try:
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4))
        ax1.plot(history.history['accuracy'],     label='Train')
        ax1.plot(history.history['val_accuracy'], label='Val')
        ax1.set_title(f'Phase {phase} Accuracy')
        ax1.legend()
        ax2.plot(history.history['loss'],     label='Train')
        ax2.plot(history.history['val_loss'], label='Val')
        ax2.set_title(f'Phase {phase} Loss')
        ax2.legend()
        plt.tight_layout()
        path = f'detection/ml/training_phase{phase}.png'
        plt.savefig(path)
        plt.close()
        print(f"📊 Plot saved: {path}")
    except Exception as e:
        print(f"⚠️  Plot error: {e}")


def train():
    print("🌿 LeafScan AI — Model Training")
    print("=" * 45)

    # Verify dataset
    if not os.path.exists(DATASET_PATH):
        raise FileNotFoundError(f"❌ '{DATASET_PATH}' folder not found!")

    folders = sorted([
        f for f in os.listdir(DATASET_PATH)
        if os.path.isdir(os.path.join(DATASET_PATH, f))
        and not f.startswith('.')
    ])
    print(f"📂 Found {len(folders)} classes: {folders}")

    total_imgs = sum(
        len(os.listdir(os.path.join(DATASET_PATH, f)))
        for f in folders
    )
    print(f"🖼  Total images: {total_imgs}")

    # Create output dir
    os.makedirs('detection/ml', exist_ok=True)

    # Generators
    print("\n📦 Loading data...")
    train_gen, val_gen = get_generators()

    # ── KEY FIX: get num_classes from actual data ──
    num_classes = len(train_gen.class_indices)
    print(f"✅ Classes detected: {num_classes}")
    print(f"   Class map: {train_gen.class_indices}")

    # Save class names to JSON
    class_names = {str(v): k for k, v in train_gen.class_indices.items()}
    with open(CLASSES_SAVE, 'w') as f:
        json.dump(class_names, f, indent=2)
    print(f"✅ Class names saved → {CLASSES_SAVE}")

    # ── Phase 1 ──────────────────────────────────────
    print(f"\n🚀 Phase 1: Training head ({EPOCHS_PHASE1} epochs max)...")
    print("-" * 45)

    model, base_model = build_model(num_classes)
    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=0.001),
        loss='categorical_crossentropy',
        metrics=['accuracy']
    )

    cb1 = [
        ModelCheckpoint(MODEL_SAVE, save_best_only=True,
                        monitor='val_accuracy', verbose=1),
        EarlyStopping(patience=5, restore_best_weights=True, verbose=1),
        ReduceLROnPlateau(factor=0.3, patience=3,
                          min_lr=1e-6, verbose=1),
    ]

    h1 = model.fit(
        train_gen,
        epochs=EPOCHS_PHASE1,
        validation_data=val_gen,
        callbacks=cb1,
        verbose=1
    )
    plot_history(h1, 1)
    best1 = max(h1.history['val_accuracy'])
    print(f"\n✅ Phase 1 best val accuracy: {best1:.4f}")

    # ── Phase 2: Fine-tune ───────────────────────────
    print(f"\n🔧 Phase 2: Fine-tuning ({EPOCHS_PHASE2} epochs max)...")
    print("-" * 45)

    base_model.trainable = True
    for layer in base_model.layers[:-20]:
        layer.trainable = False

    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=1e-5),
        loss='categorical_crossentropy',
        metrics=['accuracy']
    )

    cb2 = [
        ModelCheckpoint(MODEL_SAVE, save_best_only=True,
                        monitor='val_accuracy', verbose=1),
        EarlyStopping(patience=5, restore_best_weights=True, verbose=1),
        ReduceLROnPlateau(factor=0.2, patience=3,
                          min_lr=1e-8, verbose=1),
    ]

    h2 = model.fit(
        train_gen,
        epochs=EPOCHS_PHASE2,
        validation_data=val_gen,
        callbacks=cb2,
        verbose=1
    )
    plot_history(h2, 2)
    best2 = max(h2.history['val_accuracy'])

    print("\n" + "=" * 45)
    print(f"🎯 Training Complete!")
    print(f"   Model  : {MODEL_SAVE}")
    print(f"   Classes: {num_classes} → {list(train_gen.class_indices.keys())}")
    print(f"   Phase 1: {best1:.4f} val accuracy")
    print(f"   Phase 2: {best2:.4f} val accuracy")
    print("=" * 45)
    print("\n🚀 Now run: python manage.py runserver")


if __name__ == '__main__':
    train()