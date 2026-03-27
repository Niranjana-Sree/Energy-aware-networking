"""
train_priority.py - Train Decision Tree for Priority Prediction
Phase D: ML Model Training
"""

import pandas as pd
import numpy as np
from sklearn.tree import DecisionTreeRegressor
from sklearn.model_selection import train_test_split, GridSearchCV
from sklearn.metrics import (
    mean_absolute_error, mean_squared_error, r2_score
)
import joblib
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path


def load_priority_data():
    """Load priority features dataset"""
    print("Loading priority features...")
    df = pd.read_csv("data/processed/priority_features.csv")
    print(f"  Loaded {len(df)} samples")
    print(f"  Features: {len(df.columns) - 3} (excluding task_id, labels)")
    return df


def prepare_features(df):
    """Prepare feature matrix and labels"""
    print("\nPreparing features and labels...")
    
    # EXCLUDE medical features that leak into priority_score
    # These cause data leakage: min_spo2, max_heart_rate, max_pressure, local_alert
    leaked_features = ['min_spo2', 'max_heart_rate', 'max_pressure', 'local_alert']
    
    # Feature columns (exclude task_id, labels, and leaked features)
    feature_cols = [col for col in df.columns 
                   if col not in ['task_id', 'priority_score', 'priority_label'] + leaked_features]
    
    print(f"  ⚠️  Excluded leaked features: {leaked_features}")
    print(f"  ✅ Using {len(feature_cols)} non-leaked features: {feature_cols}")
    
    X = df[feature_cols].values
    y_score = df['priority_score'].values  # Continuous target
    y_label = df['priority_label'].values  # Categorical target
    
    print(f"  Feature matrix: {X.shape}")
    print(f"  Label distribution:")
    for label, count in pd.Series(y_label).value_counts().items():
        print(f"    {label}: {count} ({count/len(y_label)*100:.1f}%)")
    
    return X, y_score, y_label, feature_cols



def train_model(X_train, y_train):
    """Train Decision Tree with hyperparameter tuning"""
    print("\nTraining Decision Tree with GridSearchCV...")
    
    
    
    # Hyperparameter grid to prevent overfitting
    param_grid = {
        'max_depth': [3, 5, 7, 10, 15],  # Limit tree depth
        'min_samples_split': [10, 20, 50],  # Require more samples to split
        'min_samples_leaf': [5, 10, 20],  # Require more samples in leaf nodes
        'max_features': ['sqrt', 'log2', None],  # Feature subsampling
        'criterion': ['squared_error', 'friedman_mse'],
        'min_impurity_decrease': [0.0, 0.001, 0.01]  # Require improvement for split
    }


    
    # Base model
    dt = DecisionTreeRegressor(random_state=42)

    
    # Grid search with cross-validation
    grid_search = GridSearchCV(
        dt, 
        param_grid, 
        cv=5, 
        scoring='neg_mean_absolute_error',
        n_jobs=-1,
        verbose=1
    )
    
    grid_search.fit(X_train, y_train)
    
    print(f"\n  Best parameters: {grid_search.best_params_}")
    print(f"  Best CV score: {grid_search.best_score_:.4f}")
    
    return grid_search.best_estimator_
def detect_overfitting(model, X_train, y_train, X_test, y_test):
    """Compare train vs test performance to detect overfitting"""
    print("\n" + "="*60)
    print("Overfitting Detection")
    print("="*60)
    
    # Train and test predictions
    y_train_pred = model.predict(X_train)
    y_test_pred = model.predict(X_test)
    
    # Calculate metrics for both
    train_mae = mean_absolute_error(y_train, y_train_pred)
    test_mae = mean_absolute_error(y_test, y_test_pred)
    
    train_r2 = r2_score(y_train, y_train_pred)
    test_r2 = r2_score(y_test, y_test_pred)
    
    print(f"\n📊 Train vs Test Performance:")
    print(f"  Train MAE: {train_mae:.4f} | Test MAE: {test_mae:.4f}")
    print(f"  Train R²:  {train_r2:.4f}  | Test R²:  {test_r2:.4f}")
    
    # Overfitting indicators
    mae_gap = test_mae - train_mae
    r2_gap = train_r2 - test_r2
    
    print(f"\n🔍 Overfitting Indicators:")
    print(f"  MAE Gap (Test - Train): {mae_gap:.4f}")
    print(f"  R² Gap (Train - Test):  {r2_gap:.4f}")
    
    if r2_gap > 0.1:
        print(f"  ⚠️  HIGH OVERFITTING: R² gap > 0.1")
    elif r2_gap > 0.05:
        print(f"  ⚡ MODERATE OVERFITTING: R² gap > 0.05")
    else:
        print(f"  ✅ Good generalization: R² gap < 0.05")


def evaluate_model(model, X_test, y_test, feature_cols):
    """Evaluate model performance using regression metrics"""
    print("\n" + "="*60)
    print("Model Evaluation - Regression Metrics")
    print("="*60)
    
    # Predictions
    y_pred = model.predict(X_test)
    
    # Regression Metrics
    mae = mean_absolute_error(y_test, y_pred)
    rmse = np.sqrt(mean_squared_error(y_test, y_pred))
    r2 = r2_score(y_test, y_pred)
    
    print(f"\nMean Absolute Error (MAE): {mae:.4f}")
    print(f"Root Mean Squared Error (RMSE): {rmse:.4f}")
    print(f"R² Score: {r2:.4f}")
    
    # Feature importances
    print("\nTop 10 Feature Importances:")
    importances = pd.DataFrame({
        'feature': feature_cols,
        'importance': model.feature_importances_
    }).sort_values('importance', ascending=False)
    
    print(importances.head(10).to_string(index=False))
    
    # Convert to labels for auxiliary evaluation (optional)
    def score_to_label(score):
        if score >= 0.9:
            return "Critical"
        elif score >= 0.7:
            return "High"
        elif score >= 0.4:
            return "Medium"
        else:
            return "Low"
    
    y_test_labels = [score_to_label(s) for s in y_test]
    y_pred_labels = [score_to_label(s) for s in y_pred]
    
    return y_pred, y_test_labels, y_pred_labels, importances


def plot_results(y_pred, y_test, y_test_labels, y_pred_labels, importances):
    """Create visualization plots for regression analysis"""
    print("\nGenerating plots...")
    
    # Create output directory
    Path("paper/figs").mkdir(parents=True, exist_ok=True)
    
    # 1. Predicted vs Actual Scores (Regression Plot)
    plt.figure(figsize=(10, 4))
    
    plt.subplot(1, 2, 1)
    plt.scatter(y_test, y_pred, alpha=0.5, edgecolors='k', linewidth=0.5)
    plt.plot([0, 1], [0, 1], 'r--', label='Perfect Prediction', linewidth=2)
    plt.xlabel('Actual Priority Score')
    plt.ylabel('Predicted Priority Score')
    plt.title('Priority Score: Predicted vs Actual')
    plt.legend()
    plt.grid(True, alpha=0.3)
    
    # 2. Prediction Error Distribution
    plt.subplot(1, 2, 2)
    errors = y_pred - y_test
    plt.hist(errors, bins=30, edgecolor='black', alpha=0.7)
    plt.xlabel('Prediction Error')
    plt.ylabel('Frequency')
    plt.title('Priority Score Prediction Error Distribution')
    plt.axvline(x=0, color='r', linestyle='--', linewidth=2, label='Zero Error')
    plt.legend()
    plt.grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig('paper/figs/priority_regression_analysis.png', dpi=300)
    print("  Saved: paper/figs/priority_regression_analysis.png")
    plt.close()
    
    # 3. Feature Importances
    plt.figure(figsize=(10, 6))
    top_features = importances.head(10)
    plt.barh(top_features['feature'], top_features['importance'])
    plt.xlabel('Importance')
    plt.title('Top 10 Feature Importances - Priority Model')
    plt.gca().invert_yaxis()
    plt.tight_layout()
    plt.savefig('paper/figs/priority_feature_importance.png', dpi=300)
    print("  Saved: paper/figs/priority_feature_importance.png")
    plt.close()
    
    # 4. AUXILIARY: Confusion Matrix (for label-based evaluation)
    from sklearn.metrics import confusion_matrix
    cm = confusion_matrix(y_test_labels, y_pred_labels)
    plt.figure(figsize=(8, 6))
    labels = ['Low', 'Medium', 'High', 'Critical']
    sns.heatmap(cm, annot=True, fmt='d', cmap='Blues',
                xticklabels=labels, yticklabels=labels)
    plt.title('Priority Model - Confusion Matrix (Auxiliary)')
    plt.ylabel('True Label')
    plt.xlabel('Predicted Label')
    plt.tight_layout()
    plt.savefig('paper/figs/priority_confusion_matrix_auxiliary.png', dpi=300)
    print("  Saved: paper/figs/priority_confusion_matrix_auxiliary.png")
    plt.close()


def save_model(model, feature_cols):
    """Save trained model and metadata"""
    print("\nSaving model...")
    
    # Create models directory
    Path("models").mkdir(parents=True, exist_ok=True)
    
    # Save model
    model_path = "models/priority_dt.joblib"
    joblib.dump(model, model_path)
    print(f"  Model saved: {model_path}")
    
    # Save feature names
    features_path = "models/priority_features.txt"
    with open(features_path, 'w') as f:
        f.write('\n'.join(feature_cols))
    print(f"  Feature names saved: {features_path}")


def main():
    """Main training pipeline"""
    print("="*60)
    print("Priority Model Training - Decision Tree")
    print("="*60)
    
    # Load data
    df = load_priority_data()
    
    # Prepare features
    X, y_score, y_label, feature_cols = prepare_features(df)
    
    # Train-test split (70-30)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y_score, test_size=0.3, random_state=42
    )
    
    print(f"\nTrain size: {len(X_train)}")
    print(f"Test size: {len(X_test)}")
    
    # Train model
    model = train_model(X_train, y_train)
    # Detect overfitting
    detect_overfitting(model, X_train, y_train, X_test, y_test)
    
    # Evaluate
    y_pred, y_test_labels, y_pred_labels, importances = evaluate_model(model, X_test, y_test, feature_cols)
    
    # Evaluate
    y_pred, y_test_labels, y_pred_labels, importances = evaluate_model(model, X_test, y_test, feature_cols)

    
    # Plot results
    plot_results(y_pred, y_test, y_test_labels, y_pred_labels, importances)

    
    # Save model
    save_model(model, feature_cols)
    
    print("\n" + "="*60)
    print("Training Complete!")
    print("="*60)


if __name__ == "__main__":
    main()
