#!/usr/bin/env python3
"""
Train Random Forest model to predict task reliability (success/failure).
This is the second ML model in Phase E.

Input:  data/processed/reliability_features.csv
Output: models/reliability_rf.joblib
        paper/figs/reliability_confusion_matrix.png
        paper/figs/reliability_feature_importance.png
        paper/figs/reliability_roc_curve.png
"""

import pandas as pd
import numpy as np
import joblib
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split, GridSearchCV
from sklearn.metrics import (accuracy_score, classification_report, 
                             confusion_matrix, roc_curve, auc)
import matplotlib.pyplot as plt
import seaborn as sns

def load_reliability_data():
    """Load reliability features CSV."""
    print("Loading reliability features...")
    df = pd.read_csv("data/processed/reliability_features.csv")
    print(f"  Loaded {len(df)} samples")
    print(f"  Features: {len(df.columns) - 3} (excluding task_id, labels)")
    return df

def prepare_features(df):
    """Prepare feature matrix and labels."""
    print("\nPreparing features and labels...")
    
    # Features (exclude task_id, outcome_success, outcome_label)
    feature_cols = [col for col in df.columns 
               if col not in ['task_id', 'success']]

    
    X = df[feature_cols].values
    y = df['success'].values  # Binary: 0=failure, 1=success
    
    print(f"  Feature matrix: {X.shape}")
    print(f"  Label distribution:")
    print(f"    Success: {np.sum(y)} ({100*np.mean(y):.1f}%)")
    print(f"    Failure: {len(y) - np.sum(y)} ({100*(1-np.mean(y)):.1f}%)")
    
    return X, y, feature_cols

def train_model(X_train, y_train):
    """Train Random Forest with GridSearchCV."""
    print("\nTraining Random Forest with GridSearchCV...")
    
    # Hyperparameter grid
    param_grid = {
        'n_estimators': [50, 100, 200],
        'max_depth': [5, 10, 15, None],
        'min_samples_split': [2, 5, 10],
        'min_samples_leaf': [1, 2, 4],
        'max_features': ['sqrt', 'log2']
    }
    
    # Grid search with 5-fold CV
    grid_search = GridSearchCV(
        RandomForestClassifier(random_state=42, class_weight='balanced'),
        param_grid,
        cv=5,
        scoring='roc_auc',  # Use AUC for binary classification
        n_jobs=-1,
        verbose=1
    )
    
    grid_search.fit(X_train, y_train)
    
    print(f"\n  Best parameters: {grid_search.best_params_}")
    print(f"  Best CV score (AUC): {grid_search.best_score_:.4f}")
    
    return grid_search.best_estimator_

def evaluate_model(model, X_test, y_test, feature_names):
    """Evaluate model and print metrics."""
    print("\n" + "="*60)
    print("Model Evaluation")
    print("="*60)
    
    # Predictions
    y_pred = model.predict(X_test)
    y_proba = model.predict_proba(X_test)[:, 1]  # Probability of success
    
    # Accuracy
    accuracy = accuracy_score(y_test, y_pred)
    print(f"\nAccuracy: {accuracy:.4f}")
    
    # Classification report
    print("\nClassification Report:")
    print(classification_report(y_test, y_pred, 
                                target_names=['Failure', 'Success']))
    
    # Confusion matrix
    cm = confusion_matrix(y_test, y_pred)
    print("\nConfusion Matrix:")
    print(cm)
    
    # ROC-AUC
    fpr, tpr, _ = roc_curve(y_test, y_proba)
    roc_auc = auc(fpr, tpr)
    print(f"\nROC-AUC: {roc_auc:.4f}")
    
    # Feature importances
    importances = pd.DataFrame({
        'feature': feature_names,
        'importance': model.feature_importances_
    }).sort_values('importance', ascending=False)
    
    print("\nTop 10 Feature Importances:")
    print(importances.head(10).to_string(index=False))
    
    return cm, importances, fpr, tpr, roc_auc

def plot_results(cm, importances, fpr, tpr, roc_auc):
    """Generate publication-quality plots."""
    print("\nGenerating plots...")
    
    # Plot 1: Confusion Matrix
    plt.figure(figsize=(8, 6))
    sns.heatmap(cm, annot=True, fmt='d', cmap='Blues',
                xticklabels=['Failure', 'Success'],
                yticklabels=['Failure', 'Success'])
    plt.title('Reliability Model - Confusion Matrix', fontsize=14, fontweight='bold')
    plt.ylabel('Actual', fontsize=12)
    plt.xlabel('Predicted', fontsize=12)
    plt.tight_layout()
    plt.savefig('paper/figs/reliability_confusion_matrix.png', dpi=300, bbox_inches='tight')
    plt.close()
    print("  Saved: paper/figs/reliability_confusion_matrix.png")
    
    # Plot 2: Feature Importance (top 15)
    plt.figure(figsize=(10, 6))
    top_features = importances.head(15)
    plt.barh(range(len(top_features)), top_features['importance'].values)
    plt.yticks(range(len(top_features)), top_features['feature'].values)
    plt.xlabel('Importance', fontsize=12)
    plt.title('Reliability Model - Top 15 Feature Importances', 
              fontsize=14, fontweight='bold')
    plt.gca().invert_yaxis()
    plt.tight_layout()
    plt.savefig('paper/figs/reliability_feature_importance.png', dpi=300, bbox_inches='tight')
    plt.close()
    print("  Saved: paper/figs/reliability_feature_importance.png")
    
    # Plot 3: ROC Curve
    plt.figure(figsize=(8, 6))
    plt.plot(fpr, tpr, color='darkorange', lw=2,
             label=f'ROC curve (AUC = {roc_auc:.4f})')
    plt.plot([0, 1], [0, 1], color='navy', lw=2, linestyle='--', label='Random')
    plt.xlim([0.0, 1.0])
    plt.ylim([0.0, 1.05])
    plt.xlabel('False Positive Rate', fontsize=12)
    plt.ylabel('True Positive Rate', fontsize=12)
    plt.title('Reliability Model - ROC Curve', fontsize=14, fontweight='bold')
    plt.legend(loc="lower right")
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig('paper/figs/reliability_roc_curve.png', dpi=300, bbox_inches='tight')
    plt.close()
    print("  Saved: paper/figs/reliability_roc_curve.png")

def save_model(model, feature_names):
    """Save trained model and metadata."""
    print("\nSaving model...")
    
    # Save model
    joblib.dump(model, "models/reliability_rf.joblib")
    print("  Model saved: models/reliability_rf.joblib")
    
    # Save feature names
    with open("models/reliability_features.txt", 'w') as f:
        for fname in feature_names:
            f.write(f"{fname}\n")
    print("  Feature names saved: models/reliability_features.txt")

def main():
    print("="*60)
    print("Reliability Model Training - Random Forest")
    print("="*60)
    
    # Load data
    df = load_reliability_data()
    
    # Prepare features
    X, y, feature_names = prepare_features(df)
    
    # Train/test split
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.3, random_state=42, stratify=y
    )
    print(f"\nTrain size: {len(X_train)}")
    print(f"Test size: {len(X_test)}")
    
    # Train model
    model = train_model(X_train, y_train)
    
    # Evaluate model
    cm, importances, fpr, tpr, roc_auc = evaluate_model(
        model, X_test, y_test, feature_names
    )
    
    # Generate plots
    plot_results(cm, importances, fpr, tpr, roc_auc)
    
    # Save model
    save_model(model, feature_names)
    
    print("\n" + "="*60)
    print("Training Complete!")
    print("="*60)

if __name__ == "__main__":
    main()

