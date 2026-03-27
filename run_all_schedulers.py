"""
Run ML, RIEGO, and FCFS schedulers with proper adapters
"""
import sys
import os
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from simulator.run_simulation import Simulator
from simulator.utils import load_params
from scheduler.ml_scheduler import MLScheduler
from scheduler.riego_scheduler import RIEGOScheduler
from scheduler.fcfs_scheduler import FCFSScheduler


class SchedulerAdapter:
    """Universal adapter for all scheduler types"""
    def __init__(self, scheduler, scheduler_type):
        self.scheduler = scheduler
        self.scheduler_type = scheduler_type
        
    def schedule_task(self, task, nodes, current_time):
        """Unified interface that all schedulers can use"""
        try:
            # Both RIEGO and FCFS use select_node()
            selected_node = self.scheduler.select_node(task)
        except Exception as e:
            print(f"⚠️  {self.scheduler_type} scheduler error: {e}")
            # Fallback: simple round-robin
            active_nodes = [n for n in nodes if n.state == 'active' and len(n.task_queue) < 10]
            if not active_nodes:
                return None, "no_nodes_available", 0.0, None
            selected_node = min(active_nodes, key=lambda n: len(n.task_queue))
        
        if selected_node is None:
            return None, "no_nodes_available", 0.0, None
        
        priority_age = task.priority_score
        slack = task.deadline_ts - current_time - (task.est_exec_time_ms / 1000.0)
        reason = f"{self.scheduler_type}_scheduled"
        
        return selected_node, reason, priority_age, slack


def run_scheduler(name, scheduler_class, needs_nodes=False):
    """Run one scheduler and save results"""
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
    
    # Create scheduler instance
    if name == 'ml':
        # MLScheduler works directly
        sim.scheduler = MLScheduler()
    else:
        # RIEGO and FCFS need nodes passed and adapter wrapping
        if needs_nodes:
            scheduler_instance = scheduler_class(sim.nodes)
        else:
            scheduler_instance = scheduler_class()
        sim.scheduler = SchedulerAdapter(scheduler_instance, name.upper())
    
    sim.run()
    sim.save_results()
    
    print(f"\n✅ {name.upper()} completed! Results saved to {output_dir}/")
    return True


def main():
    print("\n" + "="*80)
    print("📊 RUNNING ALL THREE SCHEDULERS")
    print("="*80)
    
    results = {}
    
    # Run ML
    try:
        results['ml'] = run_scheduler('ml', MLScheduler, needs_nodes=False)
    except Exception as e:
        print(f"❌ ML failed: {e}")
        results['ml'] = False
    
    # Run RIEGO (needs nodes)
    try:
        results['riego'] = run_scheduler('riego', RIEGOScheduler, needs_nodes=True)
    except Exception as e:
        print(f"❌ RIEGO failed: {e}")
        results['riego'] = False
    
    # Run FCFS (needs nodes)
    try:
        results['fcfs'] = run_scheduler('fcfs', FCFSScheduler, needs_nodes=True)
    except Exception as e:
        print(f"❌ FCFS failed: {e}")
        results['fcfs'] = False
    
    # Summary
    print("\n" + "="*80)
    print("📊 COMPLETION SUMMARY")
    print("="*80)
    
    for name, success in results.items():
        path = Path(f'data/comparison/{name}/orchestrator_audit.csv')
        status = "✅" if path.exists() else "❌"
        print(f"{status} {name.upper()}: {'Success' if success else 'Failed'}")
    
    if all(Path(f'data/comparison/{n}/orchestrator_audit.csv').exists() for n in ['ml', 'riego', 'fcfs']):
        print("\n🎉 All schedulers completed successfully!")
        print("\n▶️  Next step: python analysis/generate_main_tables.py")
    else:
        print("\n⚠️  Some schedulers failed. Check errors above.")


if __name__ == '__main__':
    main()
