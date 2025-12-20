"""
Unit tests for card factory
"""

import pytest
from a2a.types import AgentCard, AgentSkill
from server.card_factory import CardFactory


class TestCardFactory:
    """Tests for CardFactory class"""
    
    def test_initialization(self):
        """Test card factory initialization"""
        factory = CardFactory()
        
        assert factory.base_skills is not None
        assert len(factory.base_skills) > 0
        assert all(isinstance(skill, AgentSkill) for skill in factory.base_skills)
    
    def test_base_skills_structure(self):
        """Test that base skills have correct structure"""
        factory = CardFactory()
        
        for skill in factory.base_skills:
            assert hasattr(skill, 'id')
            assert hasattr(skill, 'name')
            assert hasattr(skill, 'description')
            assert skill.id is not None
            assert skill.name is not None
    
    def test_create_default_agent_card(self):
        """Test creating default agent card"""
        factory = CardFactory()
        card = factory.create_default_agent_card()
        
        assert isinstance(card, AgentCard)
        assert card.name == "EY.ai AG-UI Server Agent"
        assert card.version == "1.0.0"
        assert len(card.skills) > 0
    
    def test_default_card_properties(self):
        """Test default agent card has expected properties"""
        factory = CardFactory()
        card = factory.create_default_agent_card()
        
        assert "text" in card.default_input_modes
        assert "text" in card.default_output_modes
        assert card.capabilities.streaming is True
    
    def test_create_custom_agent_card(self):
        """Test creating custom agent card"""
        factory = CardFactory()
        
        custom_skill = AgentSkill(
            id="custom_skill",
            name="Custom Skill",
            description="Custom skill for testing",
            tags=["custom"],
            examples=["Example 1"]
        )
        
        card = factory.create_custom_agent_card(
            name="Custom Agent",
            description="Custom agent description",
            additional_skills=[custom_skill]
        )
        
        assert card.name == "Custom Agent"
        assert card.description == "Custom agent description"
        assert len(card.skills) > len(factory.base_skills)
    
    def test_custom_card_includes_base_skills(self):
        """Test that custom cards include base skills"""
        factory = CardFactory()
        base_skill_count = len(factory.base_skills)
        
        card = factory.create_custom_agent_card(
            name="Test Agent",
            description="Test description"
        )
        
        assert len(card.skills) == base_skill_count
    
    def test_workflow_execution_skill(self):
        """Test that workflow execution skill is present"""
        factory = CardFactory()
        card = factory.create_default_agent_card()
        
        workflow_skill = next(
            (s for s in card.skills if s.id == "workflow_execution"),
            None
        )
        
        assert workflow_skill is not None
        assert "workflow" in workflow_skill.tags
