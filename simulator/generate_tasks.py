"""
generate_tasks.py - IoMT Task Generator
Generates realistic IoMT tasks with sensor bundles, priority hints, and deadlines
"""

import random
import numpy as np
from typing import List, Dict, Tuple
from simulator.schemas import Task, BundleSummary
from simulator.utils import (
    load_params, set_seed, poisson_arrival, sample_normal,
    sample_uniform, generate_task_id, generate_gateway_id,
    timestamp_to_iso, calculate_priority_label, flip_coin
)


class TaskGenerator:
    """Generates IoMT tasks based on sensor events and gateway bundling"""
    
    def __init__(self, params: Dict):
        """
        Initialize task generator
        
        Args:
            params: Configuration parameters from params.yaml
        """
        self.params = params
        self.task_counter = 0
        self.gateway_id = generate_gateway_id(1)
        
        # Extract parameters
        self.arrival_rates = params['arrival_rates']
        self.exec_time_params = params['execution_time']
        self.deadline_params = params['deadline']
        self.gateway_params = params['gateway']
        
    def generate_tasks(self, duration: float, time_step: float, 
                       start_time: float = 0.0) -> List[Task]:
        """
        Generate tasks for entire simulation duration
        
        Args:
            duration: Total simulation time (seconds)
            time_step: Time step for discrete simulation (seconds)
            start_time: Starting timestamp (default 0.0)
            
        Returns:
            List of Task objects
        """
        tasks = []
        current_time = start_time
        
        num_steps = int(duration / time_step)
        
        for step in range(num_steps):
            current_time = start_time + step * time_step
            
            # Check each task type for arrivals
            for task_type in ['emergency', 'vitals', 'environmental', 'admin']:
                lambda_rate = self.arrival_rates[task_type]
                
                if poisson_arrival(lambda_rate, time_step):
                    task = self._create_task(task_type, current_time)
                    tasks.append(task)
        
        return tasks
    
    def _create_task(self, task_type: str, arrival_time: float) -> Task:
        """
        Create a single task with all attributes
        
        Args:
            task_type: Type of task (emergency, vitals, environmental, admin)
            arrival_time: Task arrival timestamp
            
        Returns:
            Task object
        """
        self.task_counter += 1
        task_id = generate_task_id(self.task_counter)
        
        # Generate sensor bundle summary
        bundle_summary = self._generate_bundle_summary(task_type)
        
        # Generate priority hint from gateway (with noise)
        priority_hint, local_alert = self._generate_priority_hint(
            task_type, bundle_summary
        )
        
        # Calculate actual priority score (ground truth)
        priority_score = self._calculate_priority_score(
            task_type, bundle_summary, local_alert
        )
        
        # Get priority label
        priority_label = calculate_priority_label(priority_score)
        
        # Sample execution time
        exec_params = self.exec_time_params[task_type]
        est_exec_time_ms = sample_normal(
            exec_params['mean'], 
            exec_params['std'],
            min_val=10  # Minimum 10ms
        )
        
        # Sample deadline (TTL)
        deadline_params = self.deadline_params[task_type]
        ttl_seconds = sample_uniform(
            deadline_params['min'],
            deadline_params['max']
        )
        
        # Calculate deadline timestamp
        deadline_ts = arrival_time + ttl_seconds
        
        # Network propagation delay
        base_delay = self.gateway_params['base_delay']
        jitter = self.gateway_params['jitter_sigma']
        propagation_delay_s = sample_normal(base_delay, jitter, min_val=0.001)
        
        # Task size (for migration cost calculation)
        task_size_kb = sample_normal(5.0, 2.0, min_val=1.0)
        
        # Create example payload string
        example_payload = self._create_payload_string(bundle_summary)
        
        # Raw readings count (simulate bundle window)
        raw_readings_count = random.randint(1, 5)
        
        # Create task object
        task = Task(
            task_id=task_id,
            arrival_time_iso=timestamp_to_iso(arrival_time),
            arrival_time_ts=arrival_time,
            task_type=task_type,
            example_payload=example_payload,
            priority_label=priority_label,
            priority_score=priority_score,
            priority_hint=priority_hint,
            est_exec_time_ms=est_exec_time_ms,
            task_size_kb=task_size_kb,
            ttl_seconds=ttl_seconds,
            deadline_iso=timestamp_to_iso(deadline_ts),
            deadline_ts=deadline_ts,
            propagation_delay_s=propagation_delay_s,
            gateway_id=self.gateway_id,
            provenance="gw_prov",
            bundle_summary_json=bundle_summary.to_json(),
            raw_readings_count=raw_readings_count
        )
        
        return task
    
    def _generate_bundle_summary(self, task_type: str) -> BundleSummary:
        """Generate sensor readings bundle based on task type"""
        
        if task_type == 'emergency':
            # Critical vital signs
            return BundleSummary(
                max_pressure=random.uniform(75, 95),
                min_spo2=random.randint(85, 92),
                max_heart_rate=random.randint(120, 150),
                motion_flag=flip_coin(0.3)
            )
            
        elif task_type == 'vitals':
            # Normal to moderate vital signs
            return BundleSummary(
                max_pressure=random.uniform(50, 80),
                min_spo2=random.randint(92, 98),
                max_heart_rate=random.randint(60, 110),
                motion_flag=flip_coin(0.5)
            )
            
        elif task_type == 'environmental':
            # Temperature and motion
            return BundleSummary(
                temp_celsius=random.uniform(18, 28),
                motion_flag=flip_coin(0.7)
            )
            
        else:  # admin
            # No vital signs
            return BundleSummary()
    
    def _generate_priority_hint(self, task_type: str, 
                                bundle: BundleSummary) -> Tuple[str, bool]:
        """
        Generate priority hint from gateway (with noise)
        
        Returns:
            Tuple of (priority_hint, local_alert_flag)
        """
        local_alert = False
        
        # Check local alert conditions
        if bundle.max_pressure and bundle.max_pressure > 75:
            local_alert = True
        if bundle.min_spo2 and bundle.min_spo2 < 90:
            local_alert = True
            
        # Generate hint based on bundle
        if local_alert:
            hint = "HIGH"
        elif bundle.min_spo2 and bundle.min_spo2 < 95:
            hint = "MEDIUM"
        else:
            hint = "LOW"
            
        # Add noise (5% probability of flip)
        noise_prob = self.gateway_params['priority_hint_noise']
        if flip_coin(noise_prob):
            # Flip to random hint
            hint = random.choice(["HIGH", "MEDIUM", "LOW"])
            
        return hint, local_alert
    
    def _calculate_priority_score(self, task_type: str, 
                                  bundle: BundleSummary,
                                  local_alert: bool) -> float:
        """
        Calculate ground truth priority score
        This is what the ML model should learn to predict
        
        Returns:
            Priority score (0.0 to 1.0)
        """
        # Base priority by type
        type_priority = {
            'emergency': 0.9,
            'vitals': 0.6,
            'environmental': 0.3,
            'admin': 0.2
        }
        
        base_score = type_priority[task_type]
        
        # Adjust based on bundle content
        adjustment = 0.0
        
        if local_alert:
            adjustment += 0.1
            
        if bundle.min_spo2:
            if bundle.min_spo2 < 88:
                adjustment += 0.15
            elif bundle.min_spo2 < 93:
                adjustment += 0.05
                
        if bundle.max_heart_rate:
            if bundle.max_heart_rate > 130:
                adjustment += 0.1
            elif bundle.max_heart_rate > 110:
                adjustment += 0.03
                
        if bundle.max_pressure:
            if bundle.max_pressure > 85:
                adjustment += 0.1
            elif bundle.max_pressure > 75:
                adjustment += 0.05
        
        # Clamp to [0, 1]
        final_score = min(1.0, max(0.0, base_score + adjustment))
        
        return final_score
    
    def _create_payload_string(self, bundle: BundleSummary) -> str:
        """Create example payload string from bundle"""
        parts = []
        
        if bundle.min_spo2:
            parts.append(f"SpO2={bundle.min_spo2}")
        if bundle.max_heart_rate:
            parts.append(f"HR={bundle.max_heart_rate}")
        if bundle.max_pressure:
            parts.append(f"Pressure={bundle.max_pressure:.0f}")
        if bundle.temp_celsius:
            parts.append(f"Temp={bundle.temp_celsius:.1f}C")
        if bundle.motion_flag:
            parts.append("Motion=Yes")
            
        return ",".join(parts) if parts else "NoData"


def main():
    """Test task generation"""
    # Load parameters
    params = load_params()
    set_seed(params['simulation']['seed'])
    
    # Create generator
    generator = TaskGenerator(params)
    
    # Generate tasks for short duration
    duration = 60  # 1 minute test
    time_step = params['simulation']['time_step']
    
    print(f"Generating tasks for {duration}s with time_step={time_step}s...")
    tasks = generator.generate_tasks(duration, time_step)
    
    print(f"\nGenerated {len(tasks)} tasks")
    print("\nFirst 5 tasks:")
    for task in tasks[:5]:
        print(f"  {task.task_id}: {task.task_type}, priority={task.priority_score:.2f}, "
              f"deadline={task.ttl_seconds:.2f}s, payload={task.example_payload}")


if __name__ == "__main__":
    main()
