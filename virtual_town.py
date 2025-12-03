"""
Virtual Town Simulation - Prototype Society of Generic Agents
A simple agent-based simulation where NPCs interact in a small town environment.
"""

import random
import time
from datetime import datetime
from dataclasses import dataclass, field
from typing import List, Dict, Optional
from enum import Enum

class LocationType(Enum):
    PUBLIC = "public"
    SOCIAL = "social"
    COMMERCE = "commerce"
    RECREATION = "recreation"
    QUIET = "quiet"

class Mood(Enum):
    HAPPY = "happy"
    CONTENT = "content"
    NEUTRAL = "neutral"
    LONELY = "lonely"
    TIRED = "tired"
    PEACEFUL = "peaceful"
    INTERESTED = "interested"

class Personality(Enum):
    FRIENDLY = "friendly"
    RESERVED = "reserved"
    OUTGOING = "outgoing"
    THOUGHTFUL = "thoughtful"
    CURIOUS = "curious"

@dataclass
class Location:
    id: str
    name: str
    x: float
    y: float
    type: LocationType
    occupants: List[int] = field(default_factory=list) # Contains agent IDs

    def __str__(self):
        return f"{self.name} ({len(self.occupants)} occupants)"
    
@dataclass
class Relationship:
    agent_id: int
    agent_name: str
    value: float = 0.0 # -100 to 100

    def __str__(self):
        sentiment = "stranger"
        if self.value > 50:
            sentiment = "friend"
        elif self.value > 25:
            sentiment = "acquaintance"
        elif self.value < -50:
            sentiment = "enemy"
        elif self.value < -20:
            sentiment = "dislike"
        return f"{self.agent_name}: {sentiment} ({self.value:.1f})"
    
@dataclass
class Memory:
    timestamp: int
    description: str
    location: str
    agents_involved: List[int] = field(default_factory=list)

    def __str__(self):
        return f"[T:{self.timestamp}] {self.description}"
    
@dataclass
class PersistentMemory:
    timestamp: int
    description: str
    location: str
    agents_involved: List[int] = field(default_factory=list)
    emotional_impact: float = 0.0
    memory_type: str = "general" # Social, energy, entertainment, trauma, joy

    def __str__(self):
        emotion = "neutral"
        if self.emotional_impact > 30:
            emotion = "very positive"
        elif self.emotional_impact > 10:
            emotion = "positive"
        elif self.emotional_impact < -30:
            emotion = "traumatic"
        elif self.emotional_impact < -10:
            emotion = "negative"
        return f"[T:{self.timestamp}] {self.description} ({emotion})"
    
class Agent:
    def __init__(self, agent_id: int, name: str, personality: Personality):
        self.id = agent_id
        self.name = name
        self.personality = personality
        self.location_id: str = "square"
        self.x: float = 50.0
        self.y: float = 50.0

        # Stats
        self.energy: float = random.randint(70, 100)
        self.social: float = random.randint(40, 70)
        self.entertainment: float = random.randint(40, 70)
        self.mood: Mood = Mood.NEUTRAL

        # Memory and relationships
        self.memories: List[Memory] = []
        self.persistent_memories: List[PersistentMemory] = []
        self.relationships: Dict[int, Relationship] = {}

        # Preferences shaped by persistent memories
        self.location_preferences: Dict[str, float] = {} # Location Id and preference value
        self.agent_affinities: Dict[int, float] = {}     # Agent Id and affinity (beyond relationship)

    def add_memory(self, timestamp: int, description: str, location: str, agents_involved: List[int] = None):
        # Add a memory to the agent's memory list.
        memory = Memory(
            timestamp=timestamp,
            description=description,
            location=location,
            agents_involved=agents_involved or []
        )
        self.memories.append(memory)

        # Keep only recent memories
        if len(self.memories) > 50:
            self.memories = self.memories[-50:]

    def update_relationship(self, other_agent_id: int, other_agent_name: str, change: float):
        if other_agent_id not in self.relationships:
            self.relationships[other_agent_id] = Relationship(other_agent_id, other_agent_name)
        self.relationships[other_agent_id].value += change
        self.relationships[other_agent_id].value = max(-100, min(100, self.relationships[other_agent_id].value))

    def update_mood(self):
        if self.energy < 30:
            self.mood = Mood.TIRED
        elif self.entertainment < 30:
            self.mood = Mood.LONELY # BORED
        elif self.social < 30:
            self.mood = Mood.LONELY
        elif self.social > 70 and self.entertainment > 60:
            self.mood = Mood.HAPPY
        else:
            self.mood = Mood.CONTENT
    
    def get_recent_memories(self, count: int = 10) -> List[Memory]:
        return self.memories[-count:] if self.memories else []
    
    def create_persistent_memory(self, timestamp: int, description: str, location: str, agents_involved: List[int],
                                 emotional_impact: float, memory_type: str = "general"):
        persistent_mem = PersistentMemory(
            timestamp=timestamp,
            description=description,
            location=location,
            agents_involved=agents_involved,
            emotional_impact=emotional_impact,
            memory_type=memory_type
        )
        self.persistent_memories.append(persistent_mem)

        # Update location preference based on persistent memory
        if location not in self.location_preferences:
            self.location_preferences[location] = 0.0
        self.location_preferences[location] += emotional_impact * 0.5

        # Update agent affinities
        for agent_id in agents_involved:
            if agent_id not in self.agent_affinities:
                self.agent_affinities[agent_id] = 0.0
            self.agent_affinities[agent_id] += emotional_impact * 0.3

        # Keep only the most significant memories (last 20)
        if len(self.persistent_memories) > 20:
            self.persistent_memories = sorted(
                self.persistent_memories,
                key=lambda m: abs(m.emotional_impact),
                reverse=True
            )[:20]
              
    def get_location_preference(self, location_id: str) -> float:
        return self.location_preferences.get(location_id, 0.0)
    
    def get_agent_affinity(self, agent_id: int) -> float:
        return self.agent_affinities.get(agent_id, 0.0)

    def __str__(self):
        return f"{self.name} ({self.personality.value}) - {self.mood.value} [E:{self.energy:.0f} S:{self.social:.0f}]"
    
class Action:
    def __init__(self, action_type: str, **kwargs):
        self.type = action_type
        self.params = kwargs

    def __str__(self):
        if self.type == "move":
            return f"Move to {self.params.get('destination')}"
        elif self.type == "interact":
            return f"Interact with agent {self.params.get('target_id')}"
        elif self.type == "observe":
            return "Observe surroundings"
        return self.type

class VirtualTown:
    def __init__(self):
        self.time = 0
        self.locations: Dict[str, Location] = {}
        self.agents: Dict[int, Agent] = {}
        self.interaction_log: List[Dict] = []
        self.event_log: List[str] = []

        self._initialize_town()

    def _initialize_town(self):
        # Create locations
        self.locations = {
            'square': Location('square', 'Town Square', 50, 50, LocationType.PUBLIC),
            'cafe': Location('cafe', 'Cafe', 30, 30, LocationType.SOCIAL),
            'market': Location('market', 'Market', 70, 30, LocationType.COMMERCE),
            'park': Location('park', 'Park', 50, 70, LocationType.RECREATION),
            'library': Location('library', 'Library', 20, 60, LocationType.QUIET),
            'church': Location('church', 'Church', 80, 60, LocationType.QUIET)
        }

        # Create agents
        agent_configs = [
            (1, 'Alice', Personality.FRIENDLY, 'square'),
            (2, 'Bob', Personality.RESERVED, 'library'),
            (3, 'Carol', Personality.OUTGOING, 'cafe'),
            (4, 'David', Personality.THOUGHTFUL, 'park'),
            (5, 'Emma', Personality.CURIOUS, 'market')
        ]

        for agent_id, name, personality, location_id in agent_configs:
            agent = Agent(agent_id, name, personality)
            agent.location_id = location_id
            location = self.locations[location_id]
            agent.x = location.x + random.uniform(-5, 5)
            agent.y = location.y + random.uniform(-5, 5)
            location.occupants.append(agent_id)
            self.agents[agent_id] = agent

        self.log_event(f"Town initialized with {len(self.agents)} agents and {len(self.locations)} locations")

    def log_event(self, message: str):
        timestamp = datetime.now().strftime("%H:%M:%S")
        log_entry = f"[{timestamp}] [T:{self.time}] {message}"
        self.event_log.append(log_entry)
        print(log_entry)

    def get_agents_at_location(self, location_id: str) -> List[Agent]:
        return [self.agents[aid] for aid in self.locations[location_id].occupants]
    
    def get_nearby_agents(self, agent: Agent) -> List[Agent]:
        return [a for a in self.get_agents_at_location(agent.location_id) if a.id != agent.id]
    
    def decide_action(self, agent: Agent) -> Action:
        nearby_agents = self.get_nearby_agents(agent)

        # Store previous stats to detect large changes
        prev_stats = {
            'energy': agent.energy,
            'social': agent.social,
            'entertainment': agent.entertainment
        }

        # Decision factors
        needs_social = agent.social < 40
        needs_entertainment = agent.entertainment < 40
        low_energy = agent.energy < 30
        has_nearby_agents = len(nearby_agents) > 0

        # Personality influences
        social_threshold = {
            Personality.OUTGOING: 0.8,
            Personality.FRIENDLY: 0.7,
            Personality.CURIOUS: 0.6,
            Personality.THOUGHTFUL: 0.5,
            Personality.RESERVED: 0.3
        }.get(agent.personality, 0.5)

        # Decision logic
        if low_energy:
            # Got to park to rest by default. Consider preferences.
            best_location = "park"
            if agent.get_location_preference('park') < -20:
                # Negative association with park, try church instead
                best_location = "church"
            return Action("move", destination=best_location, reason="resting", prev_stats=prev_stats)
        
        elif needs_entertainment:
            entertaining_locations = ['market', 'cafe', 'square']
            # Weight by preferences
            best_location = max(entertaining_locations,
                                key=lambda loc: agent.get_location_preference(loc))
            return Action("move", destination=best_location, reason="entertainment", prev_stats=prev_stats)

        elif needs_social and not has_nearby_agents:
            social_locations = ['cafe', 'square', 'market']
            best_location = max(
                social_locations,
                key=lambda loc: agent.get_location_preference(loc)
            )
            return Action("move", destination=best_location, reason="seeking social interaction", prev_stats=prev_stats)
        
        elif has_nearby_agents and agent.social < 80 and random.random() < social_threshold:
            if agent.agent_affinities:
                nearby_with_affinity = [
                    (a, agent.get_agent_affinity(a.id))
                    for a in nearby_agents
                ]
                nearby_with_affinity.sort(key=lambda x: x[1], reverse=True)
                target = nearby_with_affinity[0][0]
            else:
                target = random.choice(nearby_agents)
            return Action("interact", target_id=target.id, reason="socializing", prev_stats=prev_stats)
        
        elif random.random() > 0.7:
            all_locations = list(self.locations.keys())
            if agent.location_preferences:
                location_weights = [
                    max(0.1, agent.get_location_preference(loc) + 10)
                    for loc in all_locations
                ]
                destination = random.choices(all_locations, weights=location_weights[0])
            else:
                destination = random.choice(all_locations)
            return Action("move", destination=destination, reason="exploring", prev_stats=prev_stats)
        
        else:
            return Action("observe", reason="observing surroundings", prev_stats=prev_stats)
        
    def execute_action(self, agent: Agent, action: Action):
        prev_stats = action.params.get('prev_stats', {
            'energy': agent.energy,
            'social': agent.social,
            'entertainment': agent.entertainment
        })

        if action.type == "move":
            destination_id = action.params['destination']
            if destination_id != agent.location_id:
                self.locations[agent.location_id].occupants.remove(agent.id)
                agent.location_id = destination_id
                location = self.locations[destination_id]
                location.occupants.append(agent.id)
                agent.x = location.x + random.uniform(-5, 5)
                agent.y = location.y + random.uniform(-5, 5)
                agent.energy -= 5

                if location.type == LocationType.RECREATION:
                    agent.entertainment += 8
                elif location.type == LocationType.SOCIAL:
                    agent.entertainment += 5
                elif location.type == LocationType.QUIET:
                    agent.entertainment += 3

                agent.add_memory(self.time, f"Moved to {location.name}", destination_id)

                self.log_event(f"{agent.name} moved to {location.name}")
        
        elif action.type == "interact":
            target_id = action.params['target_id']
            if target_id in self.agents:
                target = self.agents[target_id]

                interaction_quality = random.uniform(3, 8) # Only positive interactions for now
                is_exceptional = random.random() < 0.15

                if is_exceptional:
                    interaction_quality = random.uniform(15, 30)

                # Update stats for both agents
                social_gain = 10 + interaction_quality * 0.5
                entertainment_gain = 5 + interaction_quality * 0.3
                agent.social = min(100, agent.social + social_gain)
                agent.entertainment = min(100, agent.entertainment + entertainment_gain)
                agent.energy -= 5

                target.social = min(100, target.social + social_gain * 0.8)
                target.entertainment = min(100, target.entertainment + entertainment_gain * 0.8)

                agent.update_relationship(target.id, target.name, interaction_quality)
                target.update_relationship(agent.id, agent.name, interaction_quality)
                
                location_name = self.locations[agent.location_id].name
                agent.add_memory(self.time, f"Talked with {target.name}", agent.location_id, [target_id])
                target.add_memory(self.time, f"Talked with {agent.name}", target.location_id, [agent.id])

                # Check for significant stat changes
                if is_exceptional:
                    description = f"Had an amazing conversation with {target.name} at {location_name}"
                    agent.create_persistent_memory(
                        self.time, description, agent.location_id, [target.id], interaction_quality * 0.8, "social"
                    )
                    target.create_persistent_memory(self.time, f"Had an amazing conversation with {agent.name} at {location_name}", agent.location_id, [agent.id], interaction_quality * 0.8, "social")
                    self.log_event(f"✨ {agent.name} and {target.name} had an exceptional conversation at {location_name}!")

                # Log interaction
                self.interaction_log.append({
                    'time': self.time,
                    'agent1': agent.id,
                    'agent2': target.id,
                    'location': agent.location_id
                })

                self.log_event(f"{agent.name} had a conversation with {target.name} at {location_name}")

        elif action.type == "observe":
            agent.energy = min(100, agent.energy + 5)
            agent.social = max(0, agent.social - 2)

            location = self.locations[agent.location_id]
            if location.type == LocationType.RECREATION:
                agent.entertainment = min(100, agent.entertainment + 10)
            elif location.type == LocationType.QUIET:
                agent.entertainment = max(0, agent.entertainment - 5)
            else:
                agent.entertainment = min(100, agent.entertainment + 3)
            
            location_name = location.name
            agent.add_memory(self.time, f"Observed surroundings at {location_name}", agent.location_id)

            if random.random() > 0.8:
                self.log_event(f"{agent.name} is observing the {location_name}")
            
            self._check_for_significant_changes(agent, prev_stats)

        agent.update_mood()
    
    def _check_for_significant_changes(self, agent: Agent, prev_stats: Dict[str, float]):
        SIGNIFICANT_THRESHOLD = 20

        stat_changes = {
            'energy': agent.energy - prev_stats.get('energy', agent.energy),
            'social': agent.social - prev_stats.get('social', agent.social),
            'entertainment': agent.entertainment -prev_stats.get('entertainment', agent.entertainment)
        }

        for stat_name, change in stat_changes.items():
            if abs(change) >= SIGNIFICANT_THRESHOLD:
                location_name = self.locations[agent.location_id].name

                if change > 0:
                    description = f"Felt {stat_name} drastically improve at {location_name}"
                    memory_type = stat_name
                else:
                    description = f"Felt {stat_name} drop significantly at {location_name}"
                    memory_type = stat_name

                agent.create_persistent_memory(
                    self.time, description, agent.location_id, [], change, memory_type
                )
                self.log_event(f"💫 {agent.name} formed a lasting memory about {location_name}")

    def tick(self):
        # Advance the simulation by one turn
        self.time += 1

        for agent in self.agents.values():
            action = self.decide_action(agent)
            self.execute_action(agent, action)

    def print_status(self):
        print("\n" + "="*80)
        print(f"TIME: {self.time} | AGENTS: {len(self.agents)} | INTERACTIONS: {len(self.interaction_log)}")
        print("="*80)
        
        # Print locations
        print("\nLOCATIONS:")
        for location in self.locations.values():
            agents_here = [self.agents[aid].name for aid in location.occupants]
            print(f"  {location.name}: {', '.join(agents_here) if agents_here else '(empty)'}")
        
        # Print agents
        print("\nAGENTS:")
        for agent in self.agents.values():
            print(f"  {agent}")
            if agent.relationships:
                print(f"    Relationships: {', '.join([str(r) for r in list(agent.relationships.values())[:3]])}")
            recent = agent.get_recent_memories(3)
            if recent:
                print(f"    Recent: {recent[-1].description}")
    
    def run(self, steps: int = 10, delay: float = 1.0):
        # Run the simulation for a number of turns
        print(f"\nStarting simulation for {steps} steps...\n")
        
        for _ in range(steps):
            self.tick()
            if delay > 0:
                time.sleep(delay)
        
        self.print_status()

    def get_agent_summary(self, agent_id: int) -> str:
        if agent_id not in self.agents:
            return "Agent not found"
        
        agent = self.agents[agent_id]
        location_name = self.locations[agent.location_id].name

        summary = f"\n{'='*60}\n"
        summary += f"AGENT: {agent.name}\n"
        summary += f"{'='*60}\n"
        summary += f"Personality: {agent.personality.value}\n"
        summary += f"Location: {location_name}\n"
        summary += f"Mood: {agent.mood.value}\n"
        summary += f"Energy: {agent.energy:.1f}/100\n"
        summary += f"Social: {agent.social:.1f}/100\n"
        summary += f"Entertainment: {agent.entertainment:.1f}/100\n"
        
        if agent.relationships:
            summary += f"\nRelationships: \n"
            for rel in agent.relationships.values():
                summary += f"   - {rel}\n"

        if agent.location_preferences:
            summary += f"\nLocation Preferences:\n"
            for loc_id, pref in sorted(agent.location_preferences.items(), key=lambda x: x[1], reverse=True):
                loc_name = self.locations[loc_id].name
                sentiment = "neutral"
                if pref > 20:
                    sentiment = "loves"
                elif pref > 5:
                    sentiment = "likes"
                elif pref < -20:
                    sentiment = "dislikes"
                elif pref < -5:
                    sentiment = "uncomfortable with"
                summary += f"  - {loc_name}: {sentiment} ({pref:.1f})\n"

        if agent.persistent_memories:
            summary += f"\nFormative Memories ({len(agent.persistent_memories)}):\n"
            for mem in agent.persistent_memories[-5:]:
                summary += f"  - {mem}\n"
        
        recent_memories = agent.get_recent_memories(5)
        if recent_memories:
            summary += f"\nRecent Memories:\n"
            for mem in recent_memories:
                summary += f"   - {mem}\n"

        return summary

def main():
    town = VirtualTown()

    print("\n" + "="*80)
    print("VIRTUAL TOWN SIMULATION - PROTOTYPE AGENT SOCIETY")
    print("="*80)

    town.run(steps=200, delay=0.05)

    print(town.get_agent_summary(1))  # Show Alice's details
    print(town.get_agent_summary(3))  # Show Carol's details

if __name__ == "__main__":
    main()