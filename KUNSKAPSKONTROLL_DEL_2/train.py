import torch
import os
import shutil
from ultralytics import YOLO

def train_model():
    # --- 1. SETUP: Check Device ---
    if torch.cuda.is_available():
        device = 0
        print(f"\nGPU DETECTED: {torch.cuda.get_device_name(0)}\n")
    else:
        device = 'cpu'
        print("\nNO GPU DETECTED. Training might be slow.\n")

    # --- 2. LOAD MODEL ---
    print("Loading model 'yolov8m.pt'...")
    model = YOLO('yolov8m.pt') 

    print("--- STARTING OPTIMIZED TRAINING ---")
    
    # --- 3. TRAIN ---
    results = model.train(
        data='data.yaml',
        epochs=10,
        patience=3,
        imgsz=800,          # High resolution for text reading
        batch=8,            # Adjust batch size based on VRAM
        name='invoice_model',
        device=device,
        exist_ok=True,
        verbose=True,
        cos_lr=True,
        rect=True,          # Rectangular training (Good for A4)
        close_mosaic=20,
        box=7.5,            # Higher box loss gain
    )
    
    print("\n--- TRAINING COMPLETE ---\n")
    
    # --- 4. VALIDATE ---
    print("--- RUNNING VALIDATION ---")
    metrics = model.val()
    print(f"mAP (50): {metrics.box.map50:.4f}")

    # --- 5. SAVE ---
    source_path = os.path.join("runs", "detect", "invoice_model", "weights", "best.pt")
    destination_path = "best.pt"

    if os.path.exists(source_path):
        print(f" Copying {source_path} to root...")
        shutil.copy(source_path, destination_path)
        print("Done! 'best.pt' updated.")
    else:
        print(f" Could not find {source_path}")

if __name__ == '__main__':
    train_model()