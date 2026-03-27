"""
run_simulation.py - Main Simulation Runner
Orchestrates task generation, node management, and scheduling
"""

import pandas as pd
import numpy as np
from typing import List, Dict
import time
from datetime import datetime

from simulator.schemas import Task, NodeSnapshot, OrchestratorAudit
from simulator.node_model import FogNode
from simulator.generate_tasks import TaskGenerator
from simulator.utils import (
    load_params, set_seed, timestamp_to_iso,
    calculate_slack, calculate_priority_age
)
from simulator.schedulers.energy_aware_scheduler import EnergyAwareScheduler



class SimpleScheduler:
    """
    Simple priority-based scheduler (before ML integration)
    Will be replaced with ML-enhanced scheduler in Phase E
    """
    
    def __init__(self, params: Dict):
        self.params = params
        self.scheduler_params = params['scheduler']
        self.alpha = self.scheduler_params['alpha']
        self.p_high = self.scheduler_params['p_high']
        self.r_thresh = self.scheduler_params['r_thresh']
        
    def schedule_task(self, task: Task, nodes: List[FogNode], 
                     current_time: float) -> tuple:
        """
        Assign task to best available node
        
        Returns:
            (selected_node, assignment_reason, priority_age, slack)
        """
        # Calculate priority with aging
        waiting_time = current_time - task.arrival_time_ts
        priority_age = calculate_priority_age(
            task.priority_score, 
            waiting_time, 
            self.alpha
        )
                # Calculate priority with aging
        waiting_time = current_time - task.arrival_time_ts
        priority_age = calculate_priority_age(
            task.priority_score, 
            waiting_time, 
            self.alpha
        )
        
        # Check for preemption opportunity (high-priority task)
        if priority_age >= self.p_high:
            for node in nodes:
                if node.current_task and node.state == 'active':
                    # Get current task's priority
                    current_task = node.current_task
                    current_waiting = current_time - current_task.arrival_time_ts
                    current_priority_age = calculate_priority_age(
                        current_task.priority_score,
                        current_waiting,
                        self.alpha
                    )
                    
                    # Calculate slack for both tasks
                    new_task_slack = calculate_slack(
                        task.deadline_ts,
                        current_time,
                        task.est_exec_time_ms / 1000.0,
                        task.propagation_delay_s,
                        0  # No queue delay if preempting
                    )
                    
                    current_task_slack = calculate_slack(
                        current_task.deadline_ts,
                        current_time,
                        current_task.est_exec_time_ms / 1000.0,
                        current_task.propagation_delay_s,
                        0
                    )
                    
                    # Preempt if new task is more urgent and current has slack
                    preemption_threshold = 0.5  # seconds
                    if (priority_age > current_priority_age and 
                        new_task_slack < current_task_slack - preemption_threshold):
                        preempted = node.preempt_current_task()
                        # Assign new high-priority task immediately
                        node.enqueue(task)
                        return node, "preempted_for_high_priority", priority_age, new_task_slack
        
        

        
        # Filter available nodes
        available_nodes = [n for n in nodes if n.state in ['active', 'quarantine']]
        
        if not available_nodes:
            return None, "no_nodes_available", priority_age, None
        
        # High priority tasks need reliable nodes
        """if priority_age >= self.p_high:
            eligible = [n for n in available_nodes 
                       if n.state == 'active' and n.reliability_score >= self.r_thresh]
            
            if not eligible:
                eligible = available_nodes""" 
                # High priority tasks need reliable nodes (not new nodes)
        if priority_age >= self.p_high:
            eligible = [n for n in available_nodes 
                       if n.state == 'active' 
                       and n.reliability_score >= self.r_thresh
                       and not n.is_new]  # Skip new nodes during warm-up
            
            if not eligible:
                # Fallback: allow active nodes even if new
                eligible = [n for n in available_nodes if n.state == 'active']
                if not eligible:
                    eligible = available_nodes  # Last resort fallback

                
            # Choose node with highest reliability and lowest queue
                        # Choose node with lowest queue, then highest reliability, then random
            import random
            best_node = min(eligible, 
                          key=lambda n: (len(n.task_queue), -n.reliability_score, random.random()))

            reason = "high_priority_reliable"
        else:
            # Low/medium priority: prefer quarantine nodes or low-load nodes
            quarantine_nodes = [n for n in available_nodes if n.state == 'quarantine']
            
            if quarantine_nodes and priority_age < 0.8:
                # Send to quarantine node for testing
                best_node = min(quarantine_nodes, key=lambda n: len(n.task_queue))
                reason = "quarantine_testing"
            else:
                # Choose least loaded active node (with random tie-breaking)
                import random
                active_nodes = [n for n in available_nodes if n.state == 'active']
                if active_nodes:
                    best_node = min(active_nodes, key=lambda n: (len(n.task_queue), random.random()))
                    reason = "load_balancing"

                else:
                    best_node = min(available_nodes, key=lambda n: len(n.task_queue))
                    reason = "fallback"
        
        # Calculate slack
        queue_delay = best_node.get_queue_delay()
        slack = calculate_slack(
            task.deadline_ts,
            current_time,
            task.est_exec_time_ms / 1000.0,
            task.propagation_delay_s,
            queue_delay
        )
        
        return best_node, reason, priority_age, slack


class Simulator:
    """Main simulation orchestrator"""
    
    def __init__(self, params: Dict, seed: int = None):
        """
        Initialize simulator
        
        Args:
            params: Configuration parameters
            seed: Random seed for reproducibility
        """
        self.params = params
        
        # Set random seed
        if seed is None:
            seed = params['simulation']['seed']
        set_seed(seed)
        
        # Extract simulation parameters
        self.duration = params['simulation']['duration']
        self.time_step = params['simulation']['time_step']
        self.num_nodes = params['simulation']['num_nodes']
        
        # Initialize components
        self.task_generator = TaskGenerator(params)
        # Try to use ML scheduler, fallback to SimpleScheduler if models not found
        try:
            from simulator.schedulers.energy_aware_scheduler import EnergyAwareScheduler
            self.scheduler = EnergyAwareScheduler(
                energy_weight=0.4,
                reliability_weight=0.3,
                slack_weight=0.3
            )
            print("  ✅ Using ML-based scheduler")
        except FileNotFoundError:
            print("  ⚠️  ML models not found, using SimpleScheduler")
            self.scheduler = SimpleScheduler(params)

        self.nodes = self._create_nodes()
        
        # Tracking
        self.all_tasks = []
        self.audit_logs = []
        self.node_snapshots = []
        
        print(f"Simulator initialized: {self.num_nodes} nodes, "
              f"{self.duration}s duration, {self.time_step}s time_step")
    
    def _create_nodes(self) -> List[FogNode]:
        """Create fog nodes based on capacity configuration"""
        nodes = []
        node_id_counter = 0
        
        capacity_config = self.params['node_capacity']
        
        # Create small nodes
        for _ in range(capacity_config['small']['count']):
            node = FogNode(
                node_id=f"N{node_id_counter:03d}",
                cpu_capacity=capacity_config['small']['cpu'],
                initial_battery=np.random.uniform(0.7, 1.0),
                initial_state='active'
            )
            nodes.append(node)
            node_id_counter += 1
        
        # Create medium nodes
        for _ in range(capacity_config['medium']['count']):
            node = FogNode(
                node_id=f"N{node_id_counter:03d}",
                cpu_capacity=capacity_config['medium']['cpu'],
                initial_battery=np.random.uniform(0.7, 1.0),
                initial_state='active'
            )
            nodes.append(node)
            node_id_counter += 1
        
        # Create large nodes
        for _ in range(capacity_config['large']['count']):
            node = FogNode(
                node_id=f"N{node_id_counter:03d}",
                cpu_capacity=capacity_config['large']['cpu'],
                initial_battery=np.random.uniform(0.7, 1.0),
                initial_state='active'
            )
            nodes.append(node)
            node_id_counter += 1
        
        print(f"Created {len(nodes)} nodes: "
              f"{capacity_config['small']['count']} small, "
              f"{capacity_config['medium']['count']} medium, "
              f"{capacity_config['large']['count']} large")
        
        return nodes
    
    def run(self):
        """Run the main simulation loop"""
        print(f"\n{'='*60}")
        print(f"Starting simulation: {self.duration}s")
        print(f"{'='*60}\n")
        
        start_wall_time = time.time()
        
        # Generate all tasks upfront
        print("Generating tasks...")
        self.all_tasks = self.task_generator.generate_tasks(
            self.duration, 
            self.time_step
        )
        print(f"Generated {len(self.all_tasks)} tasks\n")
        
        # Task queue (sorted by arrival time)
        task_queue = sorted(self.all_tasks, key=lambda t: t.arrival_time_ts)
        task_idx = 0
        
        # Simulation time loop
        current_time = 0.0
        num_steps = int(self.duration / self.time_step)
        
        for step in range(num_steps):
            current_time = step * self.time_step
            
            # Process arriving tasks
            while task_idx < len(task_queue) and \
                  task_queue[task_idx].arrival_time_ts <= current_time:
                
                task = task_queue[task_idx]
                task.t_recv_orch = current_time
                
                # Schedule task
                selected_node, reason, priority_age, slack = \
                    self.scheduler.schedule_task(task, self.nodes, current_time)
                
                if selected_node:
                    # Assign task to node
                    task.assigned_node = selected_node.node_id
                    task.t_assign = current_time
                    selected_node.enqueue(task)
                    
                    # Log assignment
                    audit = OrchestratorAudit(
                        task_id=task.task_id,
                        t_recv_orch_iso=timestamp_to_iso(current_time),
                        t_recv_orch_ts=current_time,
                        t_assign_iso=timestamp_to_iso(current_time),
                        t_assign_ts=current_time,
                        assigned_node=selected_node.node_id,
                        assigned_node_reliability=selected_node.reliability_score,
                        assignment_reason=reason,
                        t_start=None,
                        t_end=None,
                        exec_time_actual_s=None,
                        success_flag=None,
                        finished_in_time=None,
                        preempted_flag=False,
                        slack_s=slack,
                        priority_age=priority_age,
                        energy_cost=None
                    )
                    self.audit_logs.append(audit)
                
                task_idx += 1
            
            # Tick all nodes
            for node in self.nodes:
                completion_info = node.tick(self.time_step, current_time)
                
                # If task completed, update audit log
                if completion_info:
                    completed_task = completion_info['task']
                    
                    # Find corresponding audit log
                    for audit in self.audit_logs:
                        if audit.task_id == completed_task.task_id:
                            audit.t_start = completed_task.t_start
                            audit.t_end = completed_task.t_end
                            audit.exec_time_actual_s = completion_info['exec_time_actual_s']
                            audit.success_flag = completion_info['success']
                            audit.finished_in_time = completion_info['finished_in_time']
                            audit.preempted_flag = completed_task.preempted
                            from simulator.utils import calculate_energy_cost
                            audit.energy_cost = calculate_energy_cost(
                            node.cpu_capacity,
                            completion_info['exec_time_actual_s'],
                            node.battery_level
                            )
                            break
            
            # Periodic node snapshots (every 10 seconds)
            if step % int(10.0 / self.time_step) == 0:
                for node in self.nodes:
                    snapshot = node.get_snapshot(current_time)
                    self.node_snapshots.append(snapshot)
            
            # Progress indicator (every 10% of simulation)
            if step % (num_steps // 10) == 0 and step > 0:
                progress = (step / num_steps) * 100
                print(f"Progress: {progress:.0f}% (t={current_time:.1f}s)")
        
        wall_time = time.time() - start_wall_time
        print(f"\n{'='*60}")
        print(f"Simulation completed in {wall_time:.2f}s wall time")
        print(f"{'='*60}\n")
        
        self._print_summary()
    
    def _print_summary(self):
        """Print simulation summary statistics"""
        total_tasks = len(self.all_tasks)
        completed = sum(1 for a in self.audit_logs if a.success_flag is not None)
        successful = sum(1 for a in self.audit_logs if a.success_flag == True)
        missed_deadline = sum(1 for a in self.audit_logs if a.finished_in_time == False)
        
        print("Simulation Summary:")
        print(f"  Total tasks generated: {total_tasks}")
        print(f"  Tasks completed: {completed}")
        print(f"  Tasks successful: {successful}")
        print(f"  Deadline misses: {missed_deadline}")
        if completed > 0:
            print(f"  Deadline miss rate: {missed_deadline/completed*100:.2f}%")
        print(f"  Node snapshots recorded: {len(self.node_snapshots)}")
        
        # Per-node summary
        print("\nNode Statistics:")
        for node in self.nodes:
            print(f"  {node.node_id}: {node.tasks_completed} tasks, "
                  f"success_rate={node.success_rate:.2f}, "
                  f"reliability={node.reliability_score:.2f}, "
                  f"state={node.state}")
    
    def save_results(self):
        """Save simulation results to CSV files"""
        output_params = self.params['output']
        
        print("\nSaving results...")
        
        # Save tasks
        tasks_df = pd.DataFrame([t.to_dict() for t in self.all_tasks])
        tasks_df.to_csv(output_params['tasks_csv'], index=False)
        print(f"  Saved {len(tasks_df)} tasks to {output_params['tasks_csv']}")
        
        # Save audit logs
        audit_df = pd.DataFrame([a.to_dict() for a in self.audit_logs])
        audit_df.to_csv(output_params['orchestrator_audit_csv'], index=False)
        print(f"  Saved {len(audit_df)} audit logs to {output_params['orchestrator_audit_csv']}")
        
        # Save node snapshots
        snapshots_df = pd.DataFrame([s.to_dict() for s in self.node_snapshots])
        snapshots_df.to_csv(output_params['node_logs_csv'], index=False)
        print(f"  Saved {len(snapshots_df)} node snapshots to {output_params['node_logs_csv']}")
        
        print("\nAll results saved successfully!")


def main():
    """Main entry point"""
    # Load parameters
    params = load_params()
    
    # Create and run simulator
    sim = Simulator(params)
    sim.run()
    sim.save_results()


if __name__ == "__main__":
    main()
