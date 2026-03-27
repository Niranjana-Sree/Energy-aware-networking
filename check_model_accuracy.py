"""
Check ML model accuracy from training outputs
"""
import pandas as pd
import numpy as np

print("\n" + "="*80)
print("📊 ML MODEL ACCURACY REPORT")
print("="*80)

# Try to load training data and check model performance
try:
    # Load priority features
    priority_df = pd.read_csv('data/processed/priority_features.csv')
    print("\n### Priority Prediction Model (Decision Tree)")
    print(f"Training samples: {len(priority_df)}")
    
    # Load reliability features  
    reliability_df = pd.read_csv('data/processed/reliability_features.csv')
    print("\n### Reliability Prediction Model (Random Forest)")
    print(f"Training samples: {len(reliability_df)}")
    
except FileNotFoundError as e:
    print(f"❌ Training data not found: {e}")

print("\n" + "="*80)
print("To get exact model accuracy, check your training logs:")
print("="*80)
print("\n1. Priority Model (Decision Tree):")
print("   Look for 'R²' or 'MAE' in training output")
print("\n2. Reliability Model (Random Forest):")
print("   Look for 'Accuracy' or 'ROC-AUC' in training output")
print("\nOr re-run training with:")
print("  python phase_d_train_priority.py")
print("  python phase_e_train_reliability.py")
