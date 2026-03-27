"""
Run ML, RIEGO, and FCFS schedulers and save results under data/comparison/
"""

import sys
import os
from pathlib import Path

# Make sure current directory is on the path
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, PROJECT_ROOT)

from run_simulation import Simulator          # uses your existing Simulator [file:251]
from utils import load_params                  # from utils.py
from scheduler.ml_scheduler import MLScheduler
from scheduler.riego_scheduler import RiegoScheduler
from scheduler.fcfs_scheduler import FCFSScheduler

def run_one(sched_name: str, sched_cls):
    print("\n" + "="*80)
    print(f"�� Running {sched_name.upper()} scheduler")
    print("="*80)

    params = load_params('config/params.yaml')

    out_dir = Path(f"data/comparison/{sched_name.lower()}")
    out_dir.mkdir(parents=True, exist_ok=True)

    # Tell simulator where to write results
    params['output']['tasks_csv'] = str(out_dir / 'tasks.csv')
    params['output']['orchestrator_audit_csv'] = str(out_dir / 'orchestrator_audit.csv')
    params['output']['node_logs_csv'] = str(out_dir / 'node_logs.csv')

    sim = Simulator(params, seed=42)
    # Swap in the desired scheduler
    sim.scheduler = sched_cls(params)

    sim.run()
    sim.save_results()

    print(f"\n✅ {sched_name.upper()} finished. Results in {out_dir}/")

def main():
    run_one("ml", MLScheduler)
    run_one("riego", RiegoScheduler)
    run_one("fcfs", FCFSScheduler)

    print("\n" + "="*80)
    print("✅ All three schedulers completed.")
    print("Now run: python analysis/generate_main_tables.py")
    print("="*80)

if __name__ == "__main__":
    main()
