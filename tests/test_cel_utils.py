"""
Unit tests for CEL utilities
"""

import pytest
from server.cel_utils import (
    CELEvaluator,
    get_cel_evaluator,
    evaluate_condition
)


class TestCELEvaluator:
    """Tests for CELEvaluator class"""
    
    def test_initialization(self):
        """Test CEL evaluator initialization"""
        evaluator = CELEvaluator()
        assert evaluator is not None
    
    def test_simple_expression(self):
        """Test parsing and evaluating simple CEL expression"""
        evaluator = get_cel_evaluator()
        
        if not evaluator.available:
            pytest.skip("CEL not available")
        
        expression = "x == 5"
        program = evaluator.parse_expression(expression)
        
        assert program is not None
        
        result = evaluator.evaluate(program, {"x": 5})
        assert result is True
        
        result = evaluator.evaluate(program, {"x": 3})
        assert result is False
    
    def test_boolean_comparison(self):
        """Test boolean comparison in CEL"""
        evaluator = get_cel_evaluator()
        
        if not evaluator.available:
            pytest.skip("CEL not available")
        
        expression = "validated == true"
        program = evaluator.parse_expression(expression)
        
        result = evaluator.evaluate(program, {"validated": True})
        assert result is True
        
        result = evaluator.evaluate(program, {"validated": False})
        assert result is False
    
    def test_string_boolean_normalization(self):
        """Test normalization of string boolean comparisons"""
        evaluator = get_cel_evaluator()
        
        if not evaluator.available:
            pytest.skip("CEL not available")
        
        expression = 'flag == "true"'
        normalized = evaluator._normalize_boolean_comparisons(expression)
        
        assert 'flag == true' in normalized
    
    def test_nested_field_access(self):
        """Test accessing nested fields in CEL"""
        evaluator = get_cel_evaluator()
        
        if not evaluator.available:
            pytest.skip("CEL not available")
        
        expression = "message.output.validated == true"
        program = evaluator.parse_expression(expression)
        
        context = {
            "message": {
                "output": {
                    "validated": True
                }
            }
        }
        
        result = evaluator.evaluate(program, context)
        assert result is True
    
    def test_invalid_expression(self):
        """Test handling of invalid CEL expression"""
        evaluator = get_cel_evaluator()
        
        if not evaluator.available:
            pytest.skip("CEL not available")
        
        expression = "invalid syntax &&& ||"
        program = evaluator.parse_expression(expression)
        
        assert program is None
    
    def test_evaluation_context_creation(self):
        """Test creation of evaluation context from message"""
        evaluator = CELEvaluator()
        
        message = {
            "output": {"data": "test"},
            "status": "success"
        }
        
        context = evaluator.create_evaluation_context(message)
        
        assert "message" in context
        assert "output" in context
        assert "status" in context
        assert context["output"] == {"data": "test"}


class TestEvaluateConditionHelper:
    """Tests for evaluate_condition helper function"""
    
    def test_evaluate_condition_true(self):
        """Test evaluating condition that returns true"""
        if not get_cel_evaluator().available:
            pytest.skip("CEL not available")
        
        result = evaluate_condition("x > 5", {"x": 10})
        assert result is True
    
    def test_evaluate_condition_false(self):
        """Test evaluating condition that returns false"""
        if not get_cel_evaluator().available:
            pytest.skip("CEL not available")
        
        result = evaluate_condition("x > 5", {"x": 3})
        assert result is False
    
    def test_evaluate_condition_unavailable(self):
        """Test evaluate_condition when CEL is unavailable"""
        evaluator = get_cel_evaluator()
        original_available = evaluator.available
        
        evaluator.available = False
        result = evaluate_condition("x > 5", {"x": 10})
        
        evaluator.available = original_available
        
        assert result is False
