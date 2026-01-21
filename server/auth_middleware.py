import os
import requests
from jose import jwt, exceptions
from functools import lru_cache
from fastapi import Request, HTTPException
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse
import logging

logger = logging.getLogger(__name__)

class AuthMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, domain: str, audience: str, algorithms: list = ["RS256"]):
        super().__init__(app)
        self.domain = domain
        self.audience = audience
        self.algorithms = algorithms
        self.jwks_url = f"https://{self.domain}/.well-known/jwks.json"

    async def dispatch(self, request: Request, call_next):
        # Skip auth for public endpoints
        if request.url.path in ["/health", "/status", "/", "/favicon.ico", "/favicon.svg", "/openapi.json", "/api"]:
            return await call_next(request)
        
        # Also skip auth for OPTIONS requests (CORS preflight)
        if request.method == "OPTIONS":
            return await call_next(request)

        # Get token from header
        auth_header = request.headers.get("Authorization")
        if not auth_header:
             return JSONResponse(status_code=401, content={"detail": "Missing Authorization Header"})

        try:
            scheme, token = auth_header.split()
            if scheme.lower() != "bearer":
                 logger.warning(f"❌ Auth Scheme Invalid: {scheme}")
                 return JSONResponse(status_code=401, content={"detail": "Invalid Authorization Scheme"})
            
            # Verify token
            logger.info(f"🔑 Verifying token for audience: {self.audience}")
            payload = self.verify_jwt(token)
            logger.info(f"✅ Token verified for user: {payload.get('sub')}")
            
            # Add user info to request state
            request.state.user = payload
            request.state.user_id = payload.get("sub")
            
        except Exception as e:
            logger.error(f"❌ Auth error: {str(e)}")
            return JSONResponse(status_code=401, content={"detail": f"Authentication failed: {str(e)}"})

        return await call_next(request)

    @lru_cache()
    def get_jwks(self):
        """Fetch and cache JWKS"""
        try:
            return requests.get(self.jwks_url).json()
        except Exception as e:
            logger.error(f"Failed to fetch JWKS: {e}")
            raise HTTPException(status_code=500, detail="Failed to fetch JWKS")

    def verify_jwt(self, token: str):
        """Verify the JWT against Auth0 JWKS"""
        
        # Get Key ID (kid) from token header
        try:
            header = jwt.get_unverified_header(token)
        except Exception:
             raise Exception("Invalid token header")
             
        rsa_key = {}
        jwks = self.get_jwks()
        
        for key in jwks["keys"]:
            if key["kid"] == header["kid"]:
                rsa_key = {
                    "kty": key["kty"],
                    "kid": key["kid"],
                    "use": key["use"],
                    "n": key["n"],
                    "e": key["e"]
                }
                break
        
        if rsa_key:
            try:
                payload = jwt.decode(
                    token,
                    rsa_key,
                    algorithms=self.algorithms,
                    audience=self.audience,
                    issuer=f"https://{self.domain}/"
                )
                return payload
            except jwt.ExpiredSignatureError:
                raise Exception("Token is expired")
            except jwt.JWTClaimsError:
                raise Exception("Incorrect claims, please check the audience and issuer")
            except Exception as e:
                raise Exception("Unable to parse authentication token")
                
        raise Exception("Unable to find appropriate key")
