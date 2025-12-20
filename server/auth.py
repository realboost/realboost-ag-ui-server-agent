"""
Token Authentication and Validation Module
Handles JWT token validation including expiration and issuer checks
"""

import jwt
import logging
from typing import Optional, Dict, Any
from datetime import datetime, timezone
from .config import get_config

logger = logging.getLogger(__name__)


def extract_bearer_token(authorization_header: Optional[str]) -> Optional[str]:
    """
    Extract Bearer token from Authorization header.
    
    Args:
        authorization_header: Authorization header value (e.g., "Bearer <token>")
        
    Returns:
        Token string without 'Bearer ' prefix, or None if header is invalid/missing
        
    Examples:
        >>> extract_bearer_token("Bearer abc123")
        'abc123'
        >>> extract_bearer_token("Bearer ")
        None
        >>> extract_bearer_token("Basic abc123")
        None
        >>> extract_bearer_token(None)
        None
    """
    if not authorization_header:
        return None
    
    # Check if header starts with "Bearer " (case-insensitive)
    if not authorization_header.lower().startswith("bearer "):
        return None
    
    # Extract token after "Bearer "
    token = authorization_header[7:].strip()
    
    # Return None if token is empty
    return token if token else None


class AuthenticationError(Exception):
    """Exception raised when token authentication fails"""
    pass


def decode_token(token: str) -> Dict[str, Any]:
    """
    Decode JWT token without verification to inspect claims.
    
    Args:
        token: JWT token string
        
    Returns:
        Dictionary containing token claims
        
    Raises:
        AuthenticationError: If token cannot be decoded
    """
    try:
        # Decode without verification to inspect claims
        decoded = jwt.decode(token, options={"verify_signature": False})
        return decoded
    except jwt.DecodeError as e:
        logger.error(f"Failed to decode token: {e}")
        raise AuthenticationError(f"Invalid token format: {str(e)}")
    except Exception as e:
        logger.error(f"Unexpected error decoding token: {e}")
        raise AuthenticationError(f"Token decode error: {str(e)}")


def validate_token(token: str) -> Dict[str, Any]:
    """
    Validate JWT token for expiration and issuer.
    
    This function checks:
    1. Token expiration (exp claim)
    2. Token issuer matches configured valid issuer (iss claim)
    
    Args:
        token: JWT token string (without 'Bearer ' prefix)
        
    Returns:
        Dictionary containing validated token claims
        
    Raises:
        AuthenticationError: If token is expired, has invalid issuer, or is malformed
    """
    config = get_config()
    
    try:
        # Decode token to get claims
        decoded_token = decode_token(token)
        
        logger.debug(f"Token claims: {decoded_token.keys()}")
        
        # Validate expiration
        if 'exp' not in decoded_token:
            logger.warning("Token does not contain 'exp' claim")
            raise AuthenticationError("Token missing expiration claim")
        
        exp_timestamp = decoded_token['exp']
        current_timestamp = datetime.now(timezone.utc).timestamp()
        
        if current_timestamp >= exp_timestamp:
            exp_datetime = datetime.fromtimestamp(exp_timestamp, tz=timezone.utc)
            logger.warning(f"Token expired at {exp_datetime.isoformat()}")
            raise AuthenticationError(f"Token expired at {exp_datetime.isoformat()}")
        
        logger.debug(f"Token expiration valid until {datetime.fromtimestamp(exp_timestamp, tz=timezone.utc).isoformat()}")
        
        # Validate issuer if configured
        if config.auth_token_issuer:
            if 'iss' not in decoded_token:
                logger.warning("Token does not contain 'iss' claim")
                raise AuthenticationError("Token missing issuer claim")
            
            token_issuer = decoded_token['iss']
            
            if token_issuer != config.auth_token_issuer:
                logger.warning(f"Invalid token issuer. Expected: {config.auth_token_issuer}, Got: {token_issuer}")
                raise AuthenticationError(
                    f"Invalid token issuer. Expected '{config.auth_token_issuer}', got '{token_issuer}'"
                )
            
            logger.debug(f"Token issuer validated: {token_issuer}")
        else:
            logger.debug("Issuer validation skipped - no issuer configured")
        
        # Optional: Validate audience if configured
        if config.auth_audience:
            if 'aud' not in decoded_token:
                logger.warning("Token does not contain 'aud' claim")
                raise AuthenticationError("Token missing audience claim")
            
            token_audience = decoded_token['aud']
            
            # Audience can be a string or list
            if isinstance(token_audience, str):
                token_audiences = [token_audience]
            else:
                token_audiences = token_audience
            
            if config.auth_audience not in token_audiences:
                logger.warning(f"Invalid token audience. Expected: {config.auth_audience}, Got: {token_audiences}")
                raise AuthenticationError(
                    f"Invalid token audience. Expected '{config.auth_audience}', got '{token_audiences}'"
                )
            
            logger.debug(f"Token audience validated: {config.auth_audience}")
        
        logger.info("Token validation successful")
        return decoded_token
        
    except AuthenticationError:
        # Re-raise authentication errors
        raise
    except jwt.ExpiredSignatureError:
        logger.warning("Token has expired")
        raise AuthenticationError("Token has expired")
    except jwt.InvalidTokenError as e:
        logger.error(f"Invalid token: {e}")
        raise AuthenticationError(f"Invalid token: {str(e)}")
    except Exception as e:
        logger.error(f"Unexpected error validating token: {e}")
        raise AuthenticationError(f"Token validation failed: {str(e)}")


def validate_request_token(token: Optional[str]) -> Optional[Dict[str, Any]]:
    """
    Validate request token if authentication is enabled.
    
    Args:
        token: JWT token string (without 'Bearer ' prefix), can be None
        
    Returns:
        Dictionary containing validated token claims if auth enabled, None if auth disabled
        
    Raises:
        AuthenticationError: If authentication is enabled and token is invalid or missing
    """
    config = get_config()
    
    # If authentication is not enabled, skip validation
    if not config.auth_enabled:
        logger.debug("Authentication disabled - skipping token validation")
        return None
    
    # If authentication is enabled, token is required
    if not token:
        logger.warning("Authentication enabled but no token provided")
        raise AuthenticationError("Authentication required - no token provided")
    
    # Validate the token
    return validate_token(token)


def extract_token_from_request(request) -> Optional[str]:
    """
    Extract Bearer token from request's Authorization header.
    
    Convenience method that combines header extraction and token parsing.
    
    Args:
        request: Starlette/FastAPI request object
        
    Returns:
        Token string without 'Bearer ' prefix, or None if not present/invalid
    """
    auth_header = request.headers.get("Authorization")
    return extract_bearer_token(auth_header)


def get_auth_state(request) -> Dict[str, Any]:
    """
    Get authentication state from request.state (set by middleware).
    
    Args:
        request: Starlette/FastAPI request object
        
    Returns:
        Dictionary containing authentication status:
        - enabled: Whether auth is enabled
        - token_provided: Whether a token was provided
        - token_valid: Whether the token is valid
        - user: User identifier from token (if available)
    """
    auth_state = {
        "enabled": getattr(request.state, 'auth_enabled', False),
        "token_provided": getattr(request.state, 'auth_token_provided', False),
        "token_valid": getattr(request.state, 'auth_token_valid', False),
    }
    
    # Add user if available
    user = getattr(request.state, 'auth_user', None)
    if user:
        auth_state["user"] = user
    
    return auth_state
