# cel_utils.py
"""
Utilities for CEL (Common Expression Language) evaluation in workflows.
Provides helpers for parsing and evaluating CEL conditions.
"""

import logging
from typing import Dict, Any, Optional, List

logger = logging.getLogger(__name__)


class CELEvaluator:
    """Helper class for CEL expression evaluation"""
    
    def __init__(self):
        """Initialize CEL evaluator with environment"""
        try:
            from celpy import Environment
            self.cel_env = Environment()
            self.available = True
        except ImportError:
            logger.warning("celpy package not installed. CEL evaluation will not be available.")
            logger.warning("Install with: pip install cel-python")
            self.cel_env = None
            self.available = False
    
    def parse_expression(self, expression: str) -> Optional[Any]:
        """
        Parse and compile a CEL expression.
        
        Args:
            expression: CEL expression string
            
        Returns:
            Compiled program or None if parsing fails
        """
        if not self.available or not self.cel_env:
            return None
        
        try:
            # Normalize string boolean comparisons to actual boolean comparisons
            normalized_expr = self._normalize_boolean_comparisons(expression)
            if normalized_expr != expression:
                logger.info(f"Normalized CEL expression:")
                logger.info(f"  Original: {expression}")
                logger.info(f"  Normalized: {normalized_expr}")
            
            ast = self.cel_env.compile(normalized_expr)
            program = self.cel_env.program(ast)
            logger.debug(f"Successfully parsed CEL expression: {normalized_expr[:100]}")
            return program
        except Exception as e:
            logger.exception(f"Failed to parse CEL expression: {e}")
            logger.error(f"Expression: {expression}")
            return None
    
    @staticmethod
    def _normalize_boolean_comparisons(expression: str) -> str:
        """
        Normalize string boolean comparisons to actual boolean comparisons.
        Converts: == "true", == "false", == "True", == "False" 
        To: == true, == false
        
        This allows .env files to use string values that will be compared 
        correctly against boolean values.
        
        Args:
            expression: Original CEL expression
            
        Returns:
            Normalized CEL expression with boolean literals
        """
        import re
        
        # Replace == "true" with == true (case-insensitive)
        expression = re.sub(r'==\s*["\']true["\']', '== true', expression, flags=re.IGNORECASE)
        
        # Replace == "false" with == false (case-insensitive)
        expression = re.sub(r'==\s*["\']false["\']', '== false', expression, flags=re.IGNORECASE)
        
        # Also handle != comparisons
        expression = re.sub(r'!=\s*["\']true["\']', '!= true', expression, flags=re.IGNORECASE)
        expression = re.sub(r'!=\s*["\']false["\']', '!= false', expression, flags=re.IGNORECASE)
        
        return expression
    
    def evaluate(self, program: Any, context: Dict[str, Any]) -> bool:
        """
        Evaluate a parsed CEL program with the given context.
        
        Args:
            program: Compiled CEL program
            context: Dictionary containing variables for evaluation
            
        Returns:
            bool: Evaluation result (defaults to False on error)
        """
        if not self.available or program is None:
            return False
        
        try:
            from celpy import celtypes
            
            # Convert Python booleans to CEL booleans in context
            cel_context = self._convert_to_cel_types(context)
            logger.info(f"CEL context after type conversion: {cel_context}")
            
            result = program.evaluate(cel_context)
            logger.info(f"CEL evaluation result: {result} (type: {type(result)})")
            
            # Convert CEL result to Python boolean
            if isinstance(result, celtypes.BoolType):
                return bool(result)
            return bool(result)
        except Exception as e:
            logger.warning(f"Failed to evaluate CEL expression: {e}")
            logger.exception("CEL evaluation error details:")
            logger.debug(f"Context: {context}")
            return False
    
    def _convert_to_cel_types(self, obj: Any) -> Any:
        """
        Recursively convert Python types to CEL types.
        
        Args:
            obj: Python object to convert
            
        Returns:
            CEL-compatible object
        """
        from celpy import celtypes
        
        if isinstance(obj, bool):
            return celtypes.BoolType(obj)
        elif isinstance(obj, dict):
            # Convert dict to CEL MapType for proper field selection support
            converted_dict = {k: self._convert_to_cel_types(v) for k, v in obj.items()}
            return celtypes.MapType(converted_dict)
        elif isinstance(obj, (list, tuple)):
            converted_list = [self._convert_to_cel_types(item) for item in obj]
            return celtypes.ListType(converted_list)
        elif isinstance(obj, int):
            return celtypes.IntType(obj)
        elif isinstance(obj, float):
            return celtypes.DoubleType(obj)
        elif isinstance(obj, str):
            return celtypes.StringType(obj)
        elif obj is None:
            return None
        else:
            return obj
    
    @staticmethod
    def create_evaluation_context(message: Dict[str, Any]) -> Dict[str, Any]:
        """
        Create a CEL evaluation context from a message.
        
        Common context structure for workflow conditions:
        - message: The full message object
        - output: Shortcut to message.output if it exists
        
        Args:
            message: Message dictionary from agent execution
            
        Returns:
            Dict containing CEL evaluation context
        """
        context = {
            "message": message
        }
        
        # Add convenient shortcuts
        if isinstance(message, dict):
            if "output" in message:
                context["output"] = message["output"]
            if "result" in message:
                context["result"] = message["result"]
            if "status" in message:
                context["status"] = message["status"]
        
        return context
    
    @staticmethod
    def has_function(obj: Any) -> bool:
        """
        CEL 'has' function implementation - checks if a field exists.
        
        Args:
            obj: Object to check
            
        Returns:
            bool: True if object exists and is not None
        """
        return obj is not None


# Singleton instance for reuse
_evaluator_instance: Optional[CELEvaluator] = None


def get_cel_evaluator() -> CELEvaluator:
    """
    Get or create the singleton CEL evaluator instance.
    
    Returns:
        CELEvaluator: Singleton evaluator instance
    """
    global _evaluator_instance
    if _evaluator_instance is None:
        _evaluator_instance = CELEvaluator()
    return _evaluator_instance


def evaluate_condition(expression: str, context: Dict[str, Any]) -> bool:
    """
    Convenience function to evaluate a CEL condition.
    
    Args:
        expression: CEL expression string
        context: Dictionary containing variables for evaluation
        
    Returns:
        bool: Evaluation result
    """
    evaluator = get_cel_evaluator()
    if not evaluator.available:
        logger.warning(f"CEL not available, cannot evaluate: {expression}")
        return False
    
    program = evaluator.parse_expression(expression)
    if program is None:
        return False
    
    return evaluator.evaluate(program, context)


def test_cel_expression(expression: str, test_cases: List[Dict[str, Any]]) -> None:
    """
    Test a CEL expression with multiple test cases.
    Useful for debugging and validation.
    
    Args:
        expression: CEL expression to test
        test_cases: List of test case contexts
    """
    evaluator = get_cel_evaluator()
    
    if not evaluator.available:
        print("CEL evaluator not available")
        return
    
    print(f"Testing expression: {expression}")
    print("=" * 80)
    
    program = evaluator.parse_expression(expression)
    if program is None:
        print("Failed to parse expression")
        return
    
    for idx, context in enumerate(test_cases, 1):
        try:
            result = evaluator.evaluate(program, context)
            print(f"Test {idx}: {result}")
            print(f"  Context: {context}")
        except Exception as e:
            print(f"Test {idx}: ERROR - {e}")
            print(f"  Context: {context}")
            import traceback
            traceback.print_exc()
        print()


# Example usage and test cases
if __name__ == "__main__":
    # Example: Testing the workflow edge condition
    test_expression = (
        "has(message.output) && "
        "message.output.data != null && "
        "(message.output.moreRequired || !message.output.validated)"
    )
    
    test_cases = [
        # Test case 1: Should evaluate to True
        {
            "message": {
                "output": {
                    "data": {"some": "data"},
                    "moreRequired": True,
                    "validated": False
                }
            }
        },
        # Test case 2: Should evaluate to False (no output)
        {
            "message": {}
        },
        # Test case 3: Should evaluate to False (data is null)
        {
            "message": {
                "output": {
                    "data": None,
                    "moreRequired": False,
                    "validated": True
                }
            }
        },
        # Test case 4: Should evaluate to True (not validated)
        {
            "message": {
                "output": {
                    "data": {"test": "value"},
                    "moreRequired": False,
                    "validated": False
                }
            }
        }
    ]
    
    test_cel_expression(test_expression, test_cases)
