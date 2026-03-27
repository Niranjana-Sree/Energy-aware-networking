"""
riego_scheduler.py - RIEGO (Reinforcement Improved Golden Eagle Optimization)
Based on: "Optimizing Task Scheduling in Fog Computing with Deadline Awareness"
Combines Golden Eagle Optimization with Q-learning reinforcement
"""

from typing import List, Optional, Tuple
import numpy as np
from simulator.schemas import Task
from simulator.node_model import FogNode
import random


class RIEGOScheduler:
    """
    RIEGO: Reinforcement Improved Golden Eagle Optimization
    Population-based optimization with Q-learning for task scheduling
    """
    
    def __init__(self, nodes: List[FogNode], 
                 population_size: int = 20,
                 max_iterations: int = 10,
                 learning_rate: float = 0.1,
                 discount_factor: float = 0.9):
        self.nodes = nodes
        self.population_size = population_size
        self.max_iterations = max_iterations
        self.learning_rate = learning_rate
        self.discount_factor = discount_factor
        self.name = "RIEGO"
        
        # Q-table for reinforcement learning
        # State: (node_load_level, task_priority_level)
        # Action: select node index
        self.q_table = np.zeros((5, 4, len(nodes)))  # 5 load levels, 4 priority levels
        
    def select_node(self, task: Task) -> Optional[FogNode]:
        """Select optimal node using RIEGO algorithm"""
        
        # Phase 1: Initialize population (candidate solutions)
        population = self._initialize_population(task)
        
        if not population:
            return None
        
        # Phase 2: Golden Eagle Optimization iterations
        best_solution = None
        best_fitness = float('-inf')
        
        for iteration in range(self.max_iterations):
            # Evaluate fitness for all candidates
            fitness_scores = [self._calculate_fitness(node, task) for node in population]
            
            # Track best solution
            max_idx = np.argmax(fitness_scores)
            if fitness_scores[max_idx] > best_fitness:
                best_fitness = fitness_scores[max_idx]
                best_solution = population[max_idx]
            
            # Update population using GEO operators
            population = self._update_population(population, fitness_scores, task)
        
        # Phase 3: Q-learning update
        if best_solution:
            self._update_q_table(task, best_solution, best_fitness)
        
        return best_solution
    
    def _initialize_population(self, task: Task) -> List[FogNode]:
        """Initialize population of candidate nodes"""
        # Filter available nodes with sufficient resources
        candidates = [n for n in self.nodes 
                     if n.state == 'active' and self._has_capacity(n, task)]
        
        if not candidates:
            return []
        
        # Create population by randomly sampling (with replacement if needed)
        pop_size = min(self.population_size, len(candidates))
        return random.choices(candidates, k=pop_size)
    
    def _calculate_fitness(self, node: FogNode, task: Task) -> float:
        """
        Calculate fitness score for node-task assignment
        Higher is better
        """
        # Factor 1: CPU availability (0-1)
        cpu_score = node.cpu_capacity - node.cpu_load / node.cpu_capacity
        
        # Factor 2: Memory availability (0-1)
        mem_score = node.memory_available / node.memory_capacity
        
        # Factor 3: Reliability (0-1)
        reliability_score = node.reliability
        
        # Factor 4: Execution time estimation (inverted, lower is better)
        exec_time = task.est_exec_time_ms / 1000.0
        max_time = 1000.0  # Normalize
        time_score = 1.0 - min(exec_time / max_time, 1.0)
        
        # Factor 5: Q-value from reinforcement learning
        state = self._get_state(node, task)
        node_idx = self.nodes.index(node)
        q_value = self.q_table[state[0], state[1], node_idx]
        q_score = 1.0 / (1.0 + np.exp(-q_value))  # Sigmoid normalization
        
        # Weighted combination
        fitness = (0.25 * cpu_score + 
                  0.20 * mem_score + 
                  0.25 * reliability_score + 
                  0.15 * time_score +
                  0.15 * q_score)
        
        return fitness
    
    def _update_population(self, population: List[FogNode], 
                          fitness_scores: List[float], 
                          task: Task) -> List[FogNode]:
        """
        Update population using Golden Eagle Optimization operators
        Includes: cruise, attack, and escape phases
        """
        new_population = []
        best_idx = np.argmax(fitness_scores)
        best_node = population[best_idx]
        
        for i, node in enumerate(population):
            # Cruise phase: exploration
            if random.random() < 0.3:
                # Explore: select random node
                candidates = [n for n in self.nodes 
                            if n.state == 'active' and self._has_capacity(n, task)]
                if candidates:
                    new_population.append(random.choice(candidates))
                else:
                    new_population.append(node)
            
            # Attack phase: exploitation
            elif random.random() < 0.7:
                # Move towards best solution
                new_population.append(best_node)
            
            # Escape phase: maintain diversity
            else:
                new_population.append(node)
        
        return new_population
    
    def _update_q_table(self, task: Task, selected_node: FogNode, reward: float):
        """Update Q-table using Q-learning"""
        state = self._get_state(selected_node, task)
        node_idx = self.nodes.index(selected_node)
        
        # Q-learning update rule
        old_q = self.q_table[state[0], state[1], node_idx]
        max_future_q = np.max(self.q_table[state[0], state[1], :])
        
        new_q = old_q + self.learning_rate * (reward + self.discount_factor * max_future_q - old_q)
        self.q_table[state[0], state[1], node_idx] = new_q
    
    def _get_state(self, node: FogNode, task: Task) -> Tuple[int, int]:
        """
        Discretize state for Q-table
        Returns: (load_level, priority_level)
        """
        # Load level: 0-4 (0=empty, 4=full)
        load_ratio = 1.0 - (node.cpu_capacity - node.cpu_load / node.cpu_capacity)
        load_level = min(int(load_ratio * 5), 4)
        
        # Priority level: 0-3 (Low, Medium, High, Critical)
        priority_map = {'Low': 0, 'Medium': 1, 'High': 2, 'Critical': 3}
        priority_level = priority_map.get(task.priority_label, 1)
        
        return (load_level, priority_level)
    
    def _has_capacity(self, node: FogNode, task: Task) -> bool:
        """Check if node has sufficient capacity"""
        return (node.cpu_capacity - node.cpu_load >= task.est_exec_time_ms / 1000.0 and
                node.memory_available >= task.task_size_kb)
