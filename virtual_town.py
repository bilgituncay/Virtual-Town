"""
Virtual Town Simulation - Prototype Society of Generic Agents
A simple agent-based simulation where NPCs interact in a small town environment.
"""

import random
import time
import json
import pickle
from datetime import datetime
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Tuple
from enum import Enum
from pathlib import Path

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
    
@dataclass
class Conversation:
    # Dialogue exchange between two agents
    timestamp: int
    agent1_id: int
    agent2_id: int
    location: str
    exchanges: List[Tuple[str, str]] = field(default_factory=list) # [(speaker_name, dialogue)]
    analysis: Optional[Dict] = None

    def get_full_text(self) -> str:
        lines = []
        for speaker, dialogue in self.exchanges:
            lines.append(f"{speaker}: {dialogue}")
        return "\n".join(lines)
    
    def __str__(self):
        return f"Conversation between agents {self.agent1_id} and {self.agent2_id} at {self.location}"
    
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

class ConversationGenerator:
    # Generates conversations using LLM

    @staticmethod
    def generate_conversation(agent1: Agent, agent2: Agent, location_name: str, use_llm: bool = False) -> Conversation:

        if not use_llm:
            return ConversationGenerator._generate_simple_conversation(agent1, agent2, location_name)
        
        context = ConversationGenerator._build_agent_context(agent1, agent2, location_name)

        try:
            # Call Anthropic API to generate conversation
            response = ConversationGenerator._call_llm_for_generation(context)
            exchanges = ConversationGenerator._parse_conversation(response, agent1.name, agent2.name)

            conversation = Conversation(
                timestamp=0,
                agent1_id=agent1.id,
                agent2_id=agent2.id,
                location=location_name,
                exchanges=exchanges
            )
            return conversation
        except Exception as e:
            print(f"LLM generation failed: {e}, falling back to simple conversation.")
            return ConversationGenerator._generate_simple_conversation(agent1, agent2, location_name)
    
    @staticmethod
    def _build_agent_context(agent1: Agent, agent2: Agent, location_name: str) -> str:

        rel1_to_2 = agent1.relationships.get(agent2.id)
        rel2_to_1 = agent2.relationships.get(agent1.id)

        rel1_desc = "stranger" if not rel1_to_2 else str(rel1_to_2).split(":")[1].strip()
        rel2_desc = "stranger" if not rel2_to_1 else str(rel2_to_1).split(":")[1].strip()

        # Get recent memories (last 3)
        recent1 = agent1.get_recent_memories(3)
        recent2 = agent2.get_recent_memories(3)

        memories1 = "; ".join([m.description for m in recent1]) if recent1 else "none"
        memories2 = "; ".join([m.description for m in recent2]) if recent2 else "none"

        context = f"""You are simulating a conversation between two people in a small town.
        
Agent 1: {agent1.name}
- Personality: {agent1.personality.value}
- Current Mood: {agent1.mood.value}
- Energy: {agent1.energy:.0f}/100
- Social need: {agent1.social:.0f}/100
- Entertainment: {agent1.entertainment:.0f}/100
- Recent activities: {memories1}
- View of {agent2.name}: {rel1_desc}

Agent 2: {agent2.name}
- Personality: {agent2.personality.value}
- Current Mood: {agent2.mood.value}
- Energy: {agent2.energy:.0f}/100
- Social need: {agent2.social:.0f}/100
- Entertainment: {agent2.entertainment:.0f}/100
- Recent activities: {memories2}
- View of {agent1.name}: {rel2_desc}

Location: {location_name}

They encounter each other at {location_name}. Generate a natural conversation with 4-6 exchanges total (each person speaking 2-3 times).

IMPORTANT INSTRUCTIONS:
1. Be authentic to their personalities - reserved people are brief, outgoing people are chatty.
2. Reflect their current mood and energy levels.
3. Their relationship status should influence familiarity, warmth and what they would be willing to share.
4. Conversations can be positive, neutral or negative, based on personalities and moods.
5. Low energy people might be irate or curt.
6. Sometimes personalities clash - reserved people might find outgoing people exhausting.
7. Format as "NAME: dialogue" on separate lines.

Generate the conversation now:"""
        
        return context
    
    @staticmethod
    def _call_llm_for_generation(context: str) -> str:
        import requests

        response = requests.post(
            "https://api.anthropic.com/v1/messages",
            headers={"Content-Type": "application/json"},
            json={
                "model": "claude-sonnet-4-20250514",
                "max_tokens": 1000,
                "messages": [{"role": "user", "content": context}]
            }
        )

        data = response.json()
        return data["content"][0]["text"]
    
    @staticmethod
    def _parse_conversation(llm_response: str, name1: str, name2: str) -> List[Tuple[str, str]]:
        # Parse LLM response into conversation exchanges
        exchanges = []
        lines = llm_response.strip().split('\n')

        for line in lines:
            line = line.strip()
            if ':' in line and (name1 in line or name2 in line):
                parts = line.split(':', 1)
                if len(parts) == 2:
                    speaker = parts[0].strip()
                    dialogue = parts[1].strip()
                    if speaker in [name1, name2]:
                        exchanges.append((speaker, dialogue))

        return exchanges
    
    @staticmethod
    def _generate_simple_conversation(agent1: Agent, agent2: Agent, location_name: str) -> Conversation:

        exchanges = []

        # Determine conversation tone based on personalities and moods
        if agent1.mood == Mood.TIRED or agent2.mood == Mood.TIRED:
            # Brief, low-energy conversation
            exchanges = [
                (agent1.name, f"Oh, hey {agent2.name}."),
                (agent2.name, f"Hi. Long day?"),
                (agent1.name, f"Yeah, exactly."),
                (agent2.name, f"Same here.")
            ]
        
        elif agent1.personality == Personality.OUTGOING or agent2.personality == Personality.OUTGOING:
            # Longer, more animated conversation
            exchanges = [
                (agent1.name, f"Hey {agent2.name}! Good to see you!"),
                (agent2.name, f"Hi {agent1.name}, how are things?"),
                (agent1.name, f"Pretty good! Nice day at the {location_name}."),
                (agent2.name, "It really is. I've been enjoying it too."),
                (agent1.name, "We should hang out more often!")
            ]
        else:
            # Standard conversation
            exchanges = [
                (agent1.name, f"Hello {agent2.name}."),
                (agent2.name, "Hey, how's it going?"),
                (agent1.name, "Not bad, you?"),
                (agent2.name, "Same, just passing through.")
            ]
        
        return Conversation(
            timestamp=0,
            agent1_id=agent1.id,
            agent2_id=agent2.id,
            location=location_name,
            exchanges=exchanges
        )

class ConversationAnalyzer:
    # Analyzes the conversations to extract emotional content and outcomes per-agent.

    @staticmethod
    def analyze_conversation(conversation: Conversation, agent1: Agent, agent2: Agent, use_llm: bool = False) -> Dict:
        if not use_llm:
            return ConversationAnalyzer._analyze_simple(conversation, agent1, agent2)
        
        try:
            # Agent 1's perspective
            analysis1 = ConversationAnalyzer._analyze_for_agent(conversation, agent1, agent2, is_agent1=True, use_llm=use_llm)
            # Agent 2's perspective
            analysis2 = ConversationAnalyzer._analyze_for_agent(conversation, agent1, agent2, is_agent1=False, use_llm=use_llm)

            # Combined analyses
            combined = {
                # Agent 1
                'emotional_quality_agent1': analysis1['emotional_quality'],
                'depth_agent1': analysis1['depth'],
                'entertainment_value_agent1': analysis1['entertainment_value'],
                'energy_impact_agent1': analysis1['energy_impact'],
                'relationship_change_agent1': analysis1['relationship_change'],
                'memorable_for_agent1': analysis1['memorable'],
                'summary_agent1': analysis1['summary'],

                # Agent 2
                'emotional_quality_agent2': analysis2['emotional_quality'],
                'depth_agent2': analysis2['depth'],
                'entertainment_value_agent2': analysis2['entertainment_value'],
                'energy_impact_agent2': analysis2['energy_impact'],
                'relationship_change_agent2': analysis2['relationship_change'],
                'memorable_for_agent2': analysis2['memorable'],
                'summary_agent2': analysis2['summary'],

                # Shared
                'topics': analysis1.get('topics', ['conversation'])
            }

            return combined

        except Exception as e:
            print(f"LLM analysis failed: {e}, falling back to simple analysis.")
            return ConversationAnalyzer._analyze_simple(conversation, agent1, agent2)
        
    @staticmethod
    def _analyze_for_agent(conversation: Conversation, analyzing_agent: Agent, other_agent: Agent, is_agent1: bool, use_llm: bool) -> Dict:

        conv_text = conversation.get_full_text()

        recent_memories = analyzing_agent.get_recent_memories(5)
        memory_text = "; ".join([m.description for m in recent_memories]) if recent_memories else "none"

        relationship = analyzing_agent.relationships.get(other_agent.id)
        rel_desc = "stranger"
        if relationship:
            if relationship.value > 50:
                rel_desc = "close friend"
            elif relationship.value > 20:
                rel_desc = "friend"
            elif relationship.value > 5:
                rel_desc = "acquiantance"
            elif relationship.value < -50:
                rel_desc = "enemy"
            elif relationship.value < -20:
                rel_desc = "someone they dislike"
            elif relationship.value < -5:
                rel_desc = "someone they're uncomfortable with"

        relevant_memories = []
        for mem in analyzing_agent.persistent_memories:
            if other_agent.id in mem.agents_involved:
                relevant_memories.append(f"{mem.description} (impact: {mem.emotional_impact:.1f})")

        past_context = "; ".join(relevant_memories[-3:]) if relevant_memories else "no significant past experiences"

        context = f"""Analyze this conversation from {analyzing_agent.name}'s perspective ONLY.

CONVERSATION:
{conv_text}

{analyzing_agent.name}'s CONTEXT:
- Personality: {analyzing_agent.personality.value}
- Current Mood: {analyzing_agent.mood.value}
- Current enery: {analyzing_agent.energy:.0f}/100 ({"low" if analyzing_agent.energy < 40 else "moderate" if analyzing_agent.energy < 70 else "high"})
- Current social: {analyzing_agent.social:.0f}/100 ({"craving connection" if analyzing_agent.social < 40 else "content" if analyzing_agent.social < 70 else "socially fulfilled"})
- Current entertainment: {analyzing_agent.entertainment:.0f}/100 ({"bored" if analyzing_agent.entertainment < 40 else "content" if analyzing_agent.entertainment < 70 else "entertained"})
- Recent activities: {memory_text}
- Relationship with {other_agent.name}: {rel_desc}
- Past significant experiences with {other_agent.name}: {past_context}

Analyze how THIS SPECIFIC PERSON ({analyzing_agent.name}) experienced this conversation given their personality, current state, and personal history.

Consider:
1. A reserved person might find the same conversation draining that an outgoing person finds energizing
2. Someone with low energy might be irritable and perceive neutral comments as annoying
3. Someone craving social connection might find even small talk deeply satisfying
4. Past negative experiences color current interactions
5. Personality affects what one considers "deep" or "entertaining"

Rate from {analyzing_agent.name}'s perspective:

1. emotional_quality (-10 to +10): How positive/negative was this FOR THEM?
    - Consider their energy level, mood and personality
    - A tired resered person might rate a chatty exchange negatively
    - Someone lonely might rate small talk very positively

2. depth (0-10): How meaningful was this TO THEM?
    - Based on their own definition of "deep"
    - Based on their current emotional needs

3. entertainment_value (-5 to +10): How engaging was this FOR THEM?
    - Based on their current boredom level
    - Based on their own personality's interests

4. energy_impact (-10 to +10): Did this energize or drain THEM?
    - Reserved people are often drained by interaction
    - Outgoing people energized by interaction
    - Low energy makes all interaction more draining

5. relationship_change(-10 to +10): How did THEIR feelings toward {other_agent.name} change?
    - Based on how the conversation aligned with their needs and personality

6. memorable (true/false): Will THEY remember this interaction long-term?
    - Very positive or very negative experiences
    - Experiences that strongly affected their needs

7. summary: One sentence capturing {analyzing_agent.name}'s subjective experience

8. topics: 1-3 topics discussed (only if you're analyzing agent1)

Respond ONLY with valid JSON:
{{
    "emotional_quality": <number>,
    "depth": <number>,
    "entertainment_value": <number>,
    "energy_impact": <number>,
    "relationship_change": <number>,
    "memorable": <boolean>,
    "summary": "<string>",
    "topics": [<strings>]
}}
"""

        if use_llm:
            try:
                response = ConversationAnalyzer._call_llf_for_analysis(context)
                return ConversationAnalyzer._parse_analysis(response)
            except:
                return ConversationAnalyzer._analyze_simple_for_agent(
                    conversation, analyzing_agent, other_agent
                )
        else:
            return ConversationAnalyzer._analyze_simple_for_agent(
                conversation, analyzing_agent, other_agent
            )
    
    @staticmethod
    def _analyze_simple_for_agent(conversation: Conversation, analyzing_agent: Agent, other_agent: Agent) -> Dict:
        
        base_quality = random.uniform(2, 7)

        # Personality compatibility
        if analyzing_agent.personality == Personality.RESERVED and other_agent.personality == Personality.OUTGOING:
            base_quality -= 3
        elif analyzing_agent.personality == Personality.OUTGOING and other_agent.personality == Personality.RESERVED:
            base_quality -= 1
        elif analyzing_agent.personality == other_agent.personality:
            base_quality += 1
        
        # Energy affects perception
        if analyzing_agent.energy < 40:
            base_quality -= 2
            energy_impact = random.uniform(-5, -2)
        elif analyzing_agent.energy > 70:
            energy_impact = random.uniform(-1, 2)
        else:
            energy_impact = random.uniform(-2, 1)
        
        # Personality affects energy drain
        if analyzing_agent.personality == Personality.RESERVED:
            energy_impact -= 2
        elif analyzing_agent.personality == Personality.OUTGOING:
            energy_impact += 1

        # Social need affects satisfaction
        if analyzing_agent.social < 40:
            base_quality += 2
        
        # Mood affects perception
        if analyzing_agent.mood == Mood.LONELY:
            base_quality += 1
        elif analyzing_agent.mood == Mood.TIRED:
            base_quality -= 1
        
        # Past relationship affects current interaction
        if other_agent.id in analyzing_agent.relationships:
            rel_value = analyzing_agent.relationships[other_agent.id].value
            base_quality += rel_value * 0.05
        
        # Rare negative interactions
        if random.random() < 0.15:
            base_quality = random.uniform(-7, -2)
        
        # Calculate other metrics based on base quality
        depth = random.uniform(1, 4) if base_quality > 0 else random.uniform(0, 2)
        entertainment = random.uniform(3, 7) if base_quality > 0 else random.uniform(-3, 2)

        # Entertainment need affects entertainment perception
        if analyzing_agent.entertainment < 40:
            entertainment += 2
        
        return {
            "emotional_quality": base_quality,
            "depth": depth,
            "entertainment_value": entertainment,
            "energy_impact": energy_impact,
            "relationship_change": base_quality * 0.8,
            "memorable": abs(base_quality) > 6 or abs(energy_impact) > 5,
            "summary": f"Had a {'good' if base_quality > 0 else 'difficult'} conversation with {other_agent.name}",
            "topics": ["small talk", "daily life"]
        }
    
    @staticmethod
    def _call_llm_for_analysis(context: str) -> str:
        import requests

        response = requests.post(
            "https://api.anthropic.com/v1/messages",
            headers={"Content-Type": "application/json"},
            json={
                "model": "claude-sonnet-4-20250514",
                "max_tokens": 1000,
                "messages": [{"role": "user", "content": context}]
            }
        )

        data = response.json()
        return data["content"][0]["text"]
    
    @staticmethod
    def _parse_analysis(llm_response: str) -> Dict:
        response_text = llm_response.strip()

        # Remove markdown code blocks if present
        if response_text.startswith('```'):
            lines = response_text.split('\n')
            response_text = '\n'.join(lines[1:-1])
        
        analysis = json.loads(response_text)
        return analysis
    
    @staticmethod
    def _analyze_simple(conversation: Conversation, agent1: Agent, agent2: Agent) -> Dict:
        
        # Fallback analysis
        analysis1 = ConversationAnalyzer._analyze_simple_for_agent(conversation, agent1, agent2)
        analysis2 = ConversationAnalyzer._analyze_simple_for_agent(conversation, agent2, agent1)

        return {
            'emotional_quality_agent1': analysis1['emotional_quality'],
            'depth_agent1': analysis1['depth'],
            'entertainment_value_agent1': analysis1['entertainment_value'],
            'energy_impact_agent1': analysis1['energy_impact'],
            'relationship_change_agent1': analysis1['relationship_change'],
            'memorable_for_agent1': analysis1['memorable'],
            'summary_agent1': analysis1['summary'],
              
            'emotional_quality_agent2': analysis2['emotional_quality'],
            'depth_agent2': analysis2['depth'],
            'entertainment_value_agent2': analysis2['entertainment_value'],
            'energy_impact_agent2': analysis2['energy_impact'],
            'relationship_change_agent2': analysis2['relationship_change'],
            'memorable_for_agent2': analysis2['memorable'],
            'summary_agent2': analysis2['summary'],
            
            'topics': analysis1['topics']
        }

class VirtualTown:
    def __init__(self, use_llm: bool = False):
        self.time = 0
        self.locations: Dict[str, Location] = {}
        self.agents: Dict[int, Agent] = {}
        self.interaction_log: List[Dict] = []
        self.conversations: List[Conversation] = []
        self.event_log: List[str] = []
        self.use_llm = use_llm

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
                destination = random.choices(all_locations, weights=location_weights)[0]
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
                location_name = self.locations[agent.location_id].name

                # Generate conversation using LLM or fallback
                conversation = ConversationGenerator.generate_conversation(
                    agent, target, location_name, use_llm=self.use_llm
                )
                conversation.timestamp = self.time
                
                analysis = ConversationAnalyzer.analyze_conversation(
                    conversation, agent, target, use_llm=self.use_llm
                )
                conversation.analysis = analysis

                self.conversations.append(conversation)

                # Apply outcomes per agent
                emotional_quality_1 = analysis['emotional_quality_agent1']
                depth_1 = analysis['depth_agent1']
                entertainment_1 = analysis['entertainment_value_agent1']
                energy_impact_1 = analysis['energy_impact_agent1']

                social_change_1 = max(-20, min(20, emotional_quality_1 * 2 + depth_1))
                entertainment_change_1 = max(-10, min(15, entertainment_1 + emotional_quality_1 * 0.5))

                agent.social = max(0, min(100, agent.social + social_change_1))
                agent.entertainment = max(0, min(100, agent.entertainment + entertainment_change_1))
                agent.energy = max(0, min(100, agent.energy + energy_impact_1))

                emotional_quality_2 = analysis['emotional_quality_agent2']
                depth_2 = analysis['depth_agent2']
                entertainment_2 = analysis['entertainment_value_agent2']
                energy_impact_2 = analysis['energy_impact_agent2']

                social_change_2 = max(-20, min(20, emotional_quality_2 * 2 + depth_2))
                entertainment_change_2 = max(-10, min(15, entertainment_2 + emotional_quality_2 * 0.5))

                target.social = max(0, min(100, target.social + social_change_2))
                target.entertainment = max(0, min(100, target.entertainment + entertainment_change_2))
                target.energy = max(0, min(100, target.energy + energy_impact_2))

                rel_change_1 = analysis['relationship_change_agent1']
                rel_change_2 = analysis['relationship_change_agent2']

                agent.update_relationship(target.id, target.name, rel_change_1)
                target.update_relationship(agent.id, agent.name, rel_change_2)

                agent.add_memory(
                    self.time,
                    analysis['summary_agent1'],
                    agent.location_id,
                    [target.id]
                )
                target.add_memory(
                    self.time,
                    analysis['summary_agent2'],
                    target.location_id,
                    [agent.id]
                )

                if analysis['memorable_for_agent1']:
                    emotional_impact = emotional_quality_1 * 3 + depth_1 * 2
                    agent.create_persistent_memory(
                        self.time,
                        analysis['summary_agent1'],
                        agent.location_id,
                        [target.id],
                        emotional_impact,
                        "social"
                    )
                
                if analysis['memorable_for_agent2']:
                    emotional_impact = emotional_quality_2 * 3 + depth_2 * 2
                    target.create_persistent_memory(
                        self.time,
                        analysis['summary_agent2'],
                        target.location_id,
                        [agent.id],
                        emotional_impact,
                        "social"
                    )

                avg_quality = (emotional_quality_1 + emotional_quality_2) / 2

                self.interaction_log.append({
                    'time': self.time,
                    'agent1': agent.id,
                    'agent2': target.id,
                    'location': agent.location_id,
                    'quality_agent1': emotional_quality_1,
                    'quality_agent2': emotional_quality_2
                })

                if avg_quality > 6:
                    self.log_event(f"✨ {agent.name} and {target.name} had a great conversation at {location_name}")
                elif avg_quality < -3:
                    self.log_event(f"💔 {agent.name} and {target.name} had a difficult exchange at {location_name}")
                elif abs(emotional_quality_1 - emotional_quality_2) > 4:
                    # Very different experiences!
                    self.log_event(f"😕 {agent.name} and {target.name} had very different takes on their conversation at {location_name}")
                else:
                    self.log_event(f"{agent.name} talked with {target.name} at {location_name}")
                
                # Log memorable conversations (if different for each agent)
                if analysis['memorable_for_agent1'] and analysis['memorable_for_agent2']:
                    self.log_event(f"💫 This conversation was memorable for both agents")
                elif analysis['memorable_for_agent1']:
                    self.log_event(f"💫 This conversation was memorable for {agent.name}")
                elif analysis['memorable_for_agent2']:
                    self.log_event(f"💫 This conversation was memorable for {target.name}")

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
    
    def get_conversation(self, agent1_id: int, agent2_id: int, index: int = -1) -> Optional[Conversation]:

        convs = [c for c in self.conversations
                if (c.agent1_id == agent1_id and c.agent2_id == agent2_id) or
                (c.agent1_id == agent2_id and c.agent2_id == agent1_id)]
        
        if not convs:
            return None
        
        return convs[index] if abs(index) <= len(convs) else None

    def save_state(self, filename: str = "town_state.pkl"):
        # Save the current state of the simulation to a file to be resumed later.
        state = {
            'time': self.time,
            'locations': self.locations,
            'agents': self.agents,
            'interaction_log': self.interaction_log,
            'conversations': self.conversations,
            'event_log': self.event_log,
            'use_llm': self.use_llm
        }

        save_path = Path(filename)
        with open(save_path, 'wb') as f:
            pickle.dump(state, f)

        print(f"\n✓ Town state saved to {filename}")
        print(f"    Time: {self.time}")
        print(f"    Agents: {len(self.agents)}")
        print(f"    Conversations: {len(self.conversations)}")
        print(f"    Interactions: {len(self.interaction_log)}")

        return save_path
    
    def load_state(self, filename: str = "town_state.pkl"):
        # Load a previously saved simulation state from a file.
        load_path = Path(filename)

        if not load_path.exists():
            print(f"✗ Save file not found: {filename}")
            return False

        with open(load_path, 'rb') as f:
            state = pickle.load(f)

        self.time = state['time']
        self.locations = state['locations']
        self.agents = state['agents']
        self.interaction_log = state['interaction_log']
        self.conversations = state['conversations']
        self.event_log = state['event_log']
        self.use_llm = state['use_llm']

        print(f"\n✓ Town state loaded from {filename}")
        print(f"    Time: {self.time}")
        print(f"    Agents: {len(self.agents)}")
        print(f"    Conversations: {len(self.conversations)}")
        print(f"    Interactions: {len(self.interaction_log)}")

        return True
    
    @staticmethod
    def load_town(filename: str = "town_state.pkl") -> Optional['VirtualTown']:
        # Create a new VirtualTown instance from a saved state.
        load_path = Path(filename)

        if not load_path.exists():
            return None
        
        town = VirtualTown.__new__(VirtualTown)

        if town.load_state(filename):
            return town
        
        return None

    def print_conversation(self, conversation: Conversation):
        
        if not conversation:
            print("No conversation found")
            return
        
        agent1 = self.agents[conversation.agent1_id]
        agent2 = self.agents[conversation.agent2_id]

        location = None
        if conversation.location in self.locations:
            location = self.locations[conversation.location]
        else:
            for loc in self.locations.values():
                if loc.name == conversation.location:
                    location = loc
                    break
        
        location_name = location.name if location else conversation.location

        print("\n" + "="*70)
        print(f"CONVERSATION at {location_name} [Time: {conversation.timestamp}]")
        print(f"{agent1.name} ({agent1.personality.value}) <-> {agent2.name} ({agent2.personality.value})")
        print("="*70)
        print()
            
        for speaker, dialogue in conversation.exchanges:
            print(f"{speaker}: {dialogue}")
            
        if conversation.analysis:
            analysis = conversation.analysis
                
            print("\n" + "-"*70)
            print(f"ANALYSIS - {agent1.name}'s Experience:")
            print("-"*70)
            print(f"Emotional Quality: {analysis['emotional_quality_agent1']:.1f}/10")
            print(f"Depth: {analysis['depth_agent1']:.1f}/10")
            print(f"Entertainment Value: {analysis['entertainment_value_agent1']:.1f}/10")
            print(f"Energy Impact: {analysis['energy_impact_agent1']:.1f}")
            print(f"Relationship Change: {analysis['relationship_change_agent1']:.1f}")
            print(f"Memorable: {analysis['memorable_for_agent1']}")
            print(f"Summary: {analysis['summary_agent1']}")
                
            print("\n" + "-"*70)
            print(f"ANALYSIS - {agent2.name}'s Experience:")
            print("-"*70)
            print(f"Emotional Quality: {analysis['emotional_quality_agent2']:.1f}/10")
            print(f"Depth: {analysis['depth_agent2']:.1f}/10")
            print(f"Entertainment Value: {analysis['entertainment_value_agent2']:.1f}/10")
            print(f"Energy Impact: {analysis['energy_impact_agent2']:.1f}")
            print(f"Relationship Change: {analysis['relationship_change_agent2']:.1f}")
            print(f"Memorable: {analysis['memorable_for_agent2']}")
            print(f"Summary: {analysis['summary_agent2']}")
                
            # Highlight if experiences differed significantly
            diff = abs(analysis['emotional_quality_agent1'] - analysis['emotional_quality_agent2'])
            if diff > 3:
                print("\n" + "!"*70)
                print(f"⚠️  DIVERGENT EXPERIENCES: {diff:.1f} point difference in emotional quality!")
                print("!"*70)
                
            print(f"\nTopics discussed: {', '.join(analysis['topics'])}")
            
        print("="*70)


def main():
    """Main function to run the simulation"""
    
    print("\n" + "="*80)
    print("VIRTUAL TOWN SIMULATION - PROTOTYPE AGENT SOCIETY")
    print("="*80)
    print("\nThis simulation supports two modes:")
    print("1. Simple mode (rule-based conversations)")
    print("2. LLM mode (AI-generated conversations with analysis)")
    print("\nRunning in SIMPLE mode (set use_llm=True to enable LLM mode)")
    print("="*80)
    
    # Check for a saved state
    save_file = Path("town_state.pkl")
    town = None

    if save_file.exists():
        print("\n✓ Found saved town state!")
        choice = input("Would you like to (C)ontinue or start (N)ew? [C/n]: ").strip().lower()

        if choice != 'n':
            town = VirtualTown.load_town("town_state.pkl")
            if town:
                print("\n" + "="*80)
                print("CONTINUING SIMULATION")
                print("="*80)
    # Create new town if not loaded
    if town is None:
        print("\n" + "="*80)
        print("STARTING NEW SIMULATION")
        print("="*80)
        town = VirtualTown(use_llm=False)
    
    # Run simulation loop
    while True:
        print("\n" + "="*80)
        print(f"Current time: {town.time}")
        print("="*80)

        # Get user choice for number of steps
        try:
            steps_input = input("\nHow many steps to run? (or 'q' to quit, 's' to show status): ").strip().lower()

            if steps_input == 'q':
                print("\nQuitting simulation...")
                break
            elif steps_input == 's':
                town.print_status()
                continue

            steps = int(steps_input)
            if steps <= 0:
                print("Please enter a positive number")
                continue

        except ValueError:
            print("Invalid input. Please enter a number, 's', or 'q'")
            continue

        # Run simulation
        town.run(steps=steps, delay=0.3)

        # Save state after running
        town.save_state("town_state.pkl")

        # Show summary
        print("\n" + "="*80)
        print("SIMULATION SUMMARY")
        print("="*80)
        print(f"Total time: {town.time}")
        print(f"Total conversations: {len(town.conversations)}")
        print(f"Total interactions: {len(town.interaction_log)}")
        
        # Ask if user wants to continue
        choice = input("\nContinue simulation? (Y/n): ").strip().lower()
        if choice == 'n':
            break
    
    # Final summary
    print("\n" + "="*80)
    print("FINAL AGENT STATES")
    print("="*80)
    
    # Show all agents briefly
    for agent in town.agents.values():
        print(f"\n{agent.name} ({agent.personality.value}):")
        print(f"  Location: {town.locations[agent.location_id].name}")
        print(f"  Mood: {agent.mood.value} [E:{agent.energy:.0f} S:{agent.social:.0f} F:{agent.entertainment:.0f}]")
        
        if agent.relationships:
            top_rel = max(agent.relationships.values(), key=lambda r: abs(r.value))
            if abs(top_rel.value) > 10:
                print(f"  Key relationship: {top_rel}")
        
        if agent.persistent_memories:
            print(f"  Formative memories: {len(agent.persistent_memories)}")
    
    # Offer detailed view
    print("\n" + "="*80)
    choice = input("\nView detailed agent summary? Enter agent name or press Enter to skip: ").strip()
    
    if choice:
        # Find agent by name (case insensitive)
        agent = None
        for a in town.agents.values():
            if a.name.lower() == choice.lower():
                agent = a
                break
        
        if agent:
            print(town.get_agent_summary(agent.id))
        else:
            print(f"Agent '{choice}' not found")
    
    # Offer conversation view
    print("\n" + "="*80)
    choice = input("\nView a conversation? Enter conversation number (1-{}) or press Enter to skip: ".format(
        len(town.conversations))).strip()
    
    if choice and choice.isdigit():
        idx = int(choice) - 1
        if 0 <= idx < len(town.conversations):
            town.print_conversation(town.conversations[idx])
        else:
            print("Invalid conversation number")
    
    print("\n" + "="*80)
    print("Thank you for using Virtual Town Simulation!")
    print("Your town state has been saved to town_state.pkl")
    print("="*80)


if __name__ == "__main__":
    main()
