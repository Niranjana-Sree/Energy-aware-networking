"""
utils.py - Utility functions for IoMT Fog Scheduler
Helper functions for random generation, time conversion, and calculations
"""

import random
import numpy as np
from datetime import datetime, timezone
from typing import Dict, Any
import yaml


def load_params(params_file: str = "params.yaml") -> Dict[str, Any]:
    """Load parameters from YAML file"""
    with open(params_file, 'r') as f:
        params = yaml.safe_load(f)
    return params


def set_seed(seed: int):
    """Set random seed for reproducibility"""
    random.seed(seed)
    np.random.seed(seed)


def timestamp_to_iso(timestamp: float) -> str:
    """Convert Unix timestamp to ISO 8601 string"""
    dt = datetime.fromtimestamp(timestamp, tz=timezone.utc)
    return dt.isoformat()


def iso_to_timestamp(iso_str: str) -> float:
    """Convert ISO 8601 string to Unix timestamp"""
    dt = datetime.fromisoformat(iso_str)
    return dt.timestamp()


def generate_task_id(counter: int) -> str:
    """Generate unique task ID"""
    return f"T{counter:05d}"


def generate_node_id(counter: int) -> str:
    """Generate unique node ID"""
    return f"N{counter:03d}"


def generate_gateway_id(counter: int) -> str:
    """Generate gateway ID"""
    return f"GW-{counter}"


def poisson_arrival(lambda_rate: float, dt: float) -> bool:
    """
    Determine if arrival occurs in time interval dt
    using Poisson process approximation
    
    Args:
        lambda_rate: Average arrival rate (events per second)
        dt: Time interval (seconds)
    
    Returns:
        True if event occurs in this interval
    """
    prob = lambda_rate * dt
    return random.random() < prob


def sample_normal(mean: float, std: float, min_val: float = 0) -> float:
    """
    Sample from normal distribution with optional minimum
    
    Args:
        mean: Mean of distribution
        std: Standard deviation
        min_val: Minimum allowed value (default 0)
    
    Returns:
        Sampled value
    """
    value = np.random.normal(mean, std)
    return max(value, min_val)


def sample_uniform(min_val: float, max_val: float) -> float:
    """Sample from uniform distribution"""
    return np.random.uniform(min_val, max_val)


def calculate_priority_label(priority_score: float) -> str:
    """
    Convert priority score to categorical label
    
    Args:
        priority_score: Continuous score (0.0 to 1.0)
    
    Returns:
        Priority label: Critical, High, Medium, or Low
    """
    if priority_score >= 0.9:
        return "Critical"
    elif priority_score >= 0.7:
        return "High"
    elif priority_score >= 0.4:
        return "Medium"
    else:
        return "Low"


def calculate_slack(deadline_ts: float, current_time: float, 
                   est_exec_s: float, propagation_s: float, 
                   queue_delay_s: float = 0) -> float:
    """
    Calculate slack time for a task
    
    Slack = deadline - (now + exec_time + propagation + queue_wait)
    
    Args:
        deadline_ts: Task deadline timestamp
        current_time: Current simulation time
        est_exec_s: Estimated execution time (seconds)
        propagation_s: Network propagation delay (seconds)
        queue_delay_s: Expected queue waiting time (seconds)
    
    Returns:
        Slack time in seconds (positive = margin, negative = will miss deadline)
    """
    total_required = current_time + est_exec_s + propagation_s + queue_delay_s
    slack = deadline_ts - total_required
    return slack


def calculate_priority_age(priority_score: float, waiting_time: float, 
                          alpha: float = 0.0005) -> float:
    """
    Calculate aged priority to prevent starvation
    
    priority_age = min(1.0, priority_score + alpha * waiting_time)
    
    Args:
        priority_score: Original priority score (0.0 to 1.0)
        waiting_time: Time spent waiting (seconds)
        alpha: Aging coefficient (default 0.0005)
    
    Returns:
        Aged priority score (0.0 to 1.0)
    """
    aged_priority = priority_score + alpha * waiting_time
    return min(1.0, aged_priority)


def update_ema_reliability(old_reliability: float, outcome: bool, 
                          alpha: float = 0.1) -> float:
    """
    Update reliability using Exponential Moving Average
    
    r_new = (1 - alpha) * r_old + alpha * outcome
    
    Args:
        old_reliability: Previous reliability score
        outcome: Task execution outcome (True=success, False=failure)
        alpha: EMA smoothing factor (default 0.1)
    
    Returns:
        Updated reliability score
    """
    outcome_value = 1.0 if outcome else 0.0
    new_reliability = (1 - alpha) * old_reliability + alpha * outcome_value
    return new_reliability


def calculate_energy_cost(cpu_capacity: float, exec_time_s: float, 
                         battery_level: float) -> float:
    """
    Estimate energy cost for task execution
    Simple linear model for simulation
    
    Args:
        cpu_capacity: Node CPU capacity
        exec_time_s: Execution time (seconds)
        battery_level: Current battery level (0.0 to 1.0)
    
    Returns:
        Energy cost (arbitrary units for comparison)
    """
    # Higher capacity nodes consume more power
    # Longer execution consumes more energy
    # Lower battery means higher cost (to preserve battery)
    base_cost = cpu_capacity * exec_time_s
    battery_penalty = 1.0 / (battery_level + 0.1)  # Avoid division by zero
    return base_cost * battery_penalty


def flip_coin(probability: float) -> bool:
    """
    Return True with given probability
    
    Args:
        probability: Probability of returning True (0.0 to 1.0)
    
    Returns:
        True or False based on probability
    """
    return random.random() < probability


def clamp(value: float, min_val: float, max_val: float) -> float:
    """Clamp value between min and max"""
    return max(min_val, min(value, max_val))
