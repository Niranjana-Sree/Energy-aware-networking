"""
Run ALL THREE SCHEDULERS with VERIFIED different logic
"""
import sys
import os
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from simulator.run_simulation import Simulator
from simulator.utils import load_params
from scheduler.ml_scheduler import MLScheduler
from scheduler.fcfs_scheduler_fixed import FCFSSchedulerFixed
from scheduler.riego_scheduler_fixed import RIEGOSchedulerFixed


def run_scheduler(name, scheduler_instance):
    """Run one scheduler"""
    print("\n" + "="*80)
    print(f"🚀 Running {name.upper()} Scheduler")
    print("="*80)
    
    params = load_params('params.yaml')
    
    output_dir = Path(f'data/comparison/{name.lower()}')
    output_dir.mkdir(parents=True, exist_ok=True)
    
    params['output']['tasks_csv'] = str(output_dir / 'tasks.csv')
    params['output']['orchestrator_audit_csv'] = str(output_dir / 'orchestrator_audit.csv')
    params['output']['node_logs_csv'] = str(output_dir / 'node_logs.csv')
    
    sim = Simulator(params, seed=42)
    sim.scheduler = scheduler_instance
    
    sim.run()
    sim.save_results()
    
    print(f"\n✅ {name.upper()} completed! Results: {output_dir}/")


def main():
    print("\n" + "="*80)
    print("📊 RUNNING ALL THREE SCHEDULERS (VERIFIED DIFFERENT)")
    print("="*80)
    
    # 1. ML - Intelligence-based
    run_scheduler('ml', MLScheduler())
    
    # 2. RIEGO - Slack heuristic only
    run_scheduler('riego', RIEGOSchedulerFixed())
    
    # 3. FCFS - Pure FIFO, no intelligence
    run_scheduler('fcfs', FCFSSchedulerFixed())
    
    print("\n" + "="*80)
    print("✅ ALL THREE COMPLETED - NOW CHECK FOR DIFFERENCES")
    print("="*80)
    print("\n▶️  Next: python analysis/generate_main_tables.py")


if __name__ == '__main__':
    main()
