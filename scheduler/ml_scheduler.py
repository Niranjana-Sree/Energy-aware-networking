
"""
ML-Based IoMT Task Scheduler.
Uses trained Decision Tree (priority) and Random Forest (reliability) models.

Phase F: Intelligent task routing based on ML predictions.
"""

import joblib
import numpy as np
import pandas as pd
import os
from typing import Dict, List, Tuple


class MLScheduler:
    """ML-based scheduler for IoMT tasks."""
    
    def __init__(self):
        """Load trained ML models and feature names."""
        print("Initializing ML Scheduler...")
        
        # Get models directory (works from any location)
        models_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "models")
        
        # Load models
        self.priority_model = joblib.load(os.path.join(models_dir, "priority_dt.joblib"))
        self.reliability_model = joblib.load(os.path.join(models_dir, "reliability_rf.joblib"))
        
        # Load feature names
        with open(os.path.join(models_dir, "priority_features.txt"), 'r') as f:
            self.priority_features = [line.strip() for line in f]
        
        with open(os.path.join(models_dir, "reliability_features.txt"), 'r') as f:
            self.reliability_features = [line.strip() for line in f]
        
        print(f"  ✅ Priority model loaded ({len(self.priority_features)} features)")
        print(f"  ✅ Reliability model loaded ({len(self.reliability_features)} features)")
    
    
    def predict_priority(self, task: Dict) -> Tuple[str, float]:
        """
        Predict task priority using Decision Tree.
        
        Args:
            task: Task dictionary with features
        
        Returns:
            (priority_label, priority_score)
        """
        # Extract features in correct order
        features = []
        for feat in self.priority_features:
            features.append(task.get(feat, 0))
        
        X = np.array(features).reshape(1, -1)
        
        # Predict priority score (regressor outputs continuous value)
        priority_score = self.priority_model.predict(X)[0]
        
        # Convert score to label
        if priority_score >= 0.9:
            priority_label = 'Critical'
        elif priority_score >= 0.7:
            priority_label = 'High'
        elif priority_score >= 0.4:
            priority_label = 'Medium'
        else:
            priority_label = 'Low'
        
        return priority_label, priority_score

    def predict_reliability(self, gateway: Dict, task: Dict) -> float:
        """
        Predict gateway reliability for this task using Random Forest.
        
        Args:
            gateway: Gateway state dictionary
            task: Task dictionary
        
        Returns:
            reliability_probability (0-1, higher = more reliable)
        """
        # Combine gateway state + task features
        features = []
        for feat in self.reliability_features:
            if feat in gateway:
                features.append(gateway[feat])
            elif feat in task:
                features.append(task[feat])
            else:
                features.append(0)
        
        X = np.array(features).reshape(1, -1)
        
        # Predict probability of success
        reliability_prob = self.reliability_model.predict_proba(X)[0][1]
        
        return reliability_prob
    
    def compute_gateway_score(self, gateway: Dict, task: Dict, 
                             priority_weight: float = 0.3,
                             reliability_weight: float = 0.4,
                             resource_weight: float = 0.3) -> float:
        """
        Compute overall score for gateway-task pair.
        
        Score = w1*priority + w2*reliability + w3*resources
        
        Args:
            gateway: Gateway state
            task: Task to schedule
            priority_weight: Weight for priority score
            reliability_weight: Weight for reliability score
            resource_weight: Weight for resource score
        
        Returns:
            Overall score (0-1, higher = better match)
        """
        # Get reliability prediction
        reliability = self.predict_reliability(gateway, task)
        
        # Resource score (normalized)
        cpu_available = 1.0 - gateway.get('cpu_load', 0.5)
        battery_available = gateway.get('battery_level', 0.5)
        queue_free = 1.0 - min(gateway.get('queue_length', 0) / 10.0, 1.0)
        
        resource_score = (cpu_available + battery_available + queue_free) / 3.0
        
        # Priority urgency (higher priority tasks need more resources)
        priority_map = {'Low': 0.25, 'Medium': 0.5, 'High': 0.75, 'Critical': 1.0}
        priority_label, _ = self.predict_priority(task)
        priority_urgency = priority_map.get(priority_label, 0.5)
        
        # Combined score
        score = (priority_weight * priority_urgency +
                reliability_weight * reliability +
                resource_weight * resource_score)
        
        return score
    
    def select_gateway(self, task: Dict, gateways: List[Dict]) -> Tuple[int, Dict]:
        """
        Select best gateway for task using ML models.
        
        Args:
            task: Task to schedule
            gateways: List of available gateway states
        
        Returns:
            (gateway_id, selection_metadata)
        """
        # Predict task priority first
        priority_label, priority_conf = self.predict_priority(task)
        
        # Score each gateway
        gateway_scores = []
        for gw in gateways:
            # Skip quarantined gateways
            if gw.get('state_quarantine', 0) == 1:
                gateway_scores.append(-1)
                continue
            
            score = self.compute_gateway_score(gw, task)
            gateway_scores.append(score)
        
        # Select gateway with highest score
        best_idx = np.argmax(gateway_scores)
        best_score = gateway_scores[best_idx]
        
        # Get reliability prediction for selected gateway
        reliability = self.predict_reliability(gateways[best_idx], task)
        
        metadata = {
            'gateway_id': best_idx,
            'priority': priority_label,
            'priority_confidence': priority_conf,
            'reliability': reliability,
            'score': best_score,
            'num_candidates': len(gateways)
        }
        
        return best_idx, metadata
    
    def schedule_batch(self, tasks: List[Dict], gateways: List[Dict]) -> pd.DataFrame:
        """
        Schedule a batch of tasks to gateways.
        
        Args:
            tasks: List of task dictionaries
            gateways: List of gateway state dictionaries
        
        Returns:
            DataFrame with scheduling results
        """
        results = []
        
        for task in tasks:
            gw_id, metadata = self.select_gateway(task, gateways)
            
            result = {
                'task_id': task.get('task_id', -1),
                'assigned_gateway': gw_id,
                'priority': metadata['priority'],
                'priority_confidence': metadata['priority_confidence'],
                'reliability': metadata['reliability'],
                'score': metadata['score']
            }
            results.append(result)
        
        return pd.DataFrame(results)


def test_scheduler():
    """Test the ML scheduler with sample data."""
    print("="*60)
    print("Testing ML Scheduler")
    print("="*60)
    
    # Initialize scheduler
    scheduler = MLScheduler()
    
    # Get data directory
    data_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data/processed")
    
    # Load sample tasks and gateways from CSV
    print("\nLoading sample data...")
    tasks_df = pd.read_csv(os.path.join(data_dir, "priority_features.csv")).head(10)
    gateways_df = pd.read_csv(os.path.join(data_dir, "reliability_features.csv")).head(5)
    
    # Convert to list of dicts
    tasks = tasks_df.to_dict('records')
    gateways = gateways_df.to_dict('records')
    
    print(f"  Loaded {len(tasks)} tasks")
    print(f"  Loaded {len(gateways)} gateways")
    
    # Schedule tasks
    print("\nScheduling tasks...")
    results = scheduler.schedule_batch(tasks, gateways)
    
    print("\nScheduling Results:")
    print(results.to_string(index=False))
    
    print("\n" + "="*60)
    print("Test Complete!")
    print("="*60)


if __name__ == "__main__":
    test_scheduler()

