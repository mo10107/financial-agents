"""
This module defines custom exceptions used throughout the application.
"""

class QdrantModuleError(Exception):
    """Base exception for all Qdrant-related errors."""
    pass

class QdrantConnectionError(QdrantModuleError):
    """Raised when there's a connection issue with Qdrant."""
    pass
    
class QdrantCollectionError(QdrantModuleError):
    """Raised for collection-related errors."""
    pass
    
class QdrantQueryError(QdrantModuleError):
    """Raised when a query fails."""
    pass

class AgentError(Exception):
    """Base exception for all agent-related errors."""
    pass
    
class ProfileAgentError(AgentError):
    """Raised when the Profile Agent encounters an error."""
    pass
    
class EligibilityAgentError(AgentError):
    """Raised when the Eligibility Agent encounters an error."""
    pass
    
class InputValidationError(AgentError):
    """Raised when input validation fails."""
    pass
    
class SchemaValidationError(AgentError):
    """Raised when data doesn't match expected schema."""
    pass

class ConfigError(Exception):
    """Base exception for configuration-related errors."""
    pass

class EnvironmentVariableError(ConfigError):
    """Raised when required environment variables are missing or invalid."""
    pass
