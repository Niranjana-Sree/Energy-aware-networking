"""
Statistical significance analysis for scheduler comparison.
Generates IEEE-style table for paper.
"""

import pandas as pd
import numpy as np
from scipy import stats


def perform_analysis():
    """Perform statistical analysis and generate table."""
    
    print("="*80)
    print("STATISTICAL SIGNIFICANCE ANALYSIS")
    print("="*80)
    
    # Load results
    df = pd.read_csv('results/comparison_results_final.csv')


    
    # Extract data by scheduler
    prism = df[df['scheduler'] == 'PRISM']
    riego = df[df['scheduler'] == 'RIEGO']
    fcfs = df[df['scheduler'] == 'FCFS']
    
    n_runs = len(prism)
    print(f"\nAnalyzing {n_runs} runs per scheduler\n")
    
    # Metrics to analyze
    metrics = {
        'Success Rate (%)': 'success_rate',
        'Deadline Misses (%)': 'deadline_miss_rate',
        'Average Latency (ms)': 'avg_latency',
        'Scheduling Overhead (ms)': 'scheduling_overhead'
    }
    
    results = []
    
    for metric_name, metric_col in metrics.items():
        prism_vals = prism[metric_col].values
        riego_vals = riego[metric_col].values
        fcfs_vals = fcfs[metric_col].values
        
        # Compute statistics
        prism_mean = np.mean(prism_vals)
        prism_sd = np.std(prism_vals, ddof=1)
        riego_mean = np.mean(riego_vals)
        riego_sd = np.std(riego_vals, ddof=1)
        fcfs_mean = np.mean(fcfs_vals)
        fcfs_sd = np.std(fcfs_vals, ddof=1)
        
        # Statistical tests
        use_wilcoxon_riego = (prism_sd == 0 or riego_sd == 0)
        use_wilcoxon_fcfs = (prism_sd == 0 or fcfs_sd == 0)
        
        # PRISM vs RIEGO
        if use_wilcoxon_riego:
            _, p_riego = stats.wilcoxon(prism_vals, riego_vals)
            test_riego = '*'
        else:
            _, p_riego = stats.ttest_rel(prism_vals, riego_vals)
            test_riego = ''
        
        # PRISM vs FCFS
        if use_wilcoxon_fcfs:
            _, p_fcfs = stats.wilcoxon(prism_vals, fcfs_vals)
            test_fcfs = '*'
        else:
            _, p_fcfs = stats.ttest_rel(prism_vals, fcfs_vals)
            test_fcfs = ''
        
        # Format p-values
        def format_pval(p, marker):
            if p < 0.001:
                return f'< 0.001{marker}'
            else:
                return f'{p:.3f}{marker}'
        
        results.append({
            'Metric': metric_name,
            'PRISM (Mean ± SD)': f'{prism_mean:.2f} ± {prism_sd:.2f}',
            'RIEGO (Mean ± SD)': f'{riego_mean:.2f} ± {riego_sd:.2f}',
            'FCFS (Mean ± SD)': f'{fcfs_mean:.2f} ± {fcfs_sd:.2f}',
            'p-value (PRISM vs RIEGO)': format_pval(p_riego, test_riego),
            'p-value (PRISM vs FCFS)': format_pval(p_fcfs, test_fcfs)
        })
    
    # Create DataFrame
    results_df = pd.DataFrame(results)
    
    # Save
    results_df.to_csv('results/statistical_analysis.csv', index=False)

    
    # Print table
    print("Table X. Statistical Significance of PRISM vs Baselines")
    print(f"Means ± SD over {n_runs} runs; paired t-tests (two-tailed).")
    print("* Wilcoxon signed-rank test used where variance constraints apply.\n")
    print(results_df.to_string(index=False))
    print("\n" + "="*80)
    print("✅ Analysis complete!")
    print("Saved to: results/statistical_analysis.csv")
    print("="*80)


if __name__ == "__main__":
    perform_analysis()

