"""
Aging Coefficient Sensitivity Analysis
Tests impact of different alpha values on starvation prevention
"""

import sys
sys.path.append('..')

import numpy as np
import pandas as pd
from simulator.simulation import FogSimulation
import yaml

def run_aging_sensitivity():
    """Test different aging coefficients"""
    
    # Alpha values to test
    alpha_values = [0.0, 0.1, 0.3, 0.5, 0.7, 1.0]
    results = []
    
    print("=" * 80)
    print("AGING COEFFICIENT SENSITIVITY ANALYSIS")
    print("=" * 80)
    
    for alpha in alpha_values:
        print(f"\nTesting α = {alpha}...")
        
        # Load params
        with open('../params.yaml', 'r') as f:
            params = yaml.safe_load(f)
        
        # Override aging coefficient
        params['scheduler']['ml']['aging_coefficient'] = alpha
        
        # Run simulation
        sim = FogSimulation(params)
        results_dict = sim.run()
        
        # Calculate starvation metrics
        tasks = results_dict['tasks']
        total_tasks = len(tasks)
        
        # Count starved tasks (waited > 2x their deadline)
        starved = 0
        waiting_times = []
        
        for task in tasks:
            if task.get('start_time'):
                wait = task['start_time'] - task['arrival_time']
                waiting_times.append(wait * 1000)  # to ms
                
                # Starvation: waited > 150% of deadline
                if wait > 1.5 * task['deadline']:
                    starved += 1
        
        starvation_rate = (starved / total_tasks) * 100 if total_tasks > 0 else 0
        avg_wait = np.mean(waiting_times) if waiting_times else 0
        std_wait = np.std(waiting_times) if waiting_times else 0
        
        results.append({
            'alpha': alpha,
            'starvation_rate': round(starvation_rate, 1),
            'avg_waiting_time': round(avg_wait, 1),
            'std_waiting_time': round(std_wait, 1),
            'success_rate': round(results_dict.get('success_rate', 0), 2)
        })
        
        print(f"  Starvation: {starvation_rate:.1f}%")
        print(f"  Avg Wait: {avg_wait:.1f}ms")
    
    # Save results
    df = pd.DataFrame(results)
    df.to_csv('results/aging_sensitivity.csv', index=False)
    
    print("\n" + "=" * 80)
    print("RESULTS")
    print("=" * 80)
    print(df.to_string(index=False))
    print(f"\nSaved to: results/aging_sensitivity.csv")
    
    return df

if __name__ == "__main__":
    run_aging_sensitivity()
