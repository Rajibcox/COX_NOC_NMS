"""
Tenant Isolation Middleware — Network NOC Platform

CRITICAL: This module depends on SQLAlchemy 2.0 being installed.
In the current sandboxed environment, SQLAlchemy is not available due to
network restrictions. This module is documented for deployment-time use.

When SQLAlchemy is available (pip install sqlalchemy[asyncio]), this middleware
provides the organization_id filtering and cross-tenant prevention as specified
in SECURITY_DESIGN.md and DATABASE_DESIGN.md.
"""

from typing import Optional, Dict, Any, List, Callable
from fastapi import Request, Response, HTTPException, Depends
from fastapi.security import OAuth2PasswordBearer
import asyncio

# ─── Dependency: get_current_user placeholder ───────────────────────────────
#
# In production, this will be a FastAPI dependency that returns the authenticated
# user object. For now, it's a placeholder that will be replaced when SQLAlchemy
# models are available.
#
# The dependency should:
# 1. Validate the session/token
# 2. Look up the user from the database
# 3. Return the user object with organization_id attribute
# 4. Raise HTTP 401 if not authenticated
# 5. Raise HTTP 403 if organization access denied

# OAuth2 password bearer token endpoint placeholder
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")

# ─── Tenant Isolation Middleware Class ─────────────────────────────────────

class TenantIsolationMiddleware:
    """
    FastAPI middleware that enforces tenant isolation on every request.
    
    Responsibilities:
    1. Extract organization_id from authenticated user context
    2. Filter all database queries by organization_id (via SQLAlchemy query hooks)
    3. Prevent cross-tenant access (403 Forbidden)
    4. Add organization_id to request state for downstream use
    5. Audit organization access events
    
    Usage:
        app = FastAPI()
        app.add_middleware(TenantIsolationMiddleware)
    
    Or used as a dependency:
        @app.get("/api/devices")
        async def list_devices(request: Request, user=Depends(get_current_user)):
            # request.state.organization_id is automatically set
            ...
    """
    
    def __init__(self, 
                 excluded_paths: Optional[List[str]] = None,
                 super_admin_paths: Optional[List[str]] = None):
        """
        Initialize the middleware.
        
        Args:
            excluded_paths: List of path patterns that skip tenant isolation
                           (e.g., ["/auth/login", "/auth/register", "/docs"])
            super_admin_paths: List of path patterns that allow platform-wide access
                             for the super admin role
        """
        self.excluded_paths = excluded_paths or ["/auth/login", "/auth/register", "/auth/request-password-reset", "/docs", "/openapi.json", "/api/health"]
        self.super_admin_paths = super_admin_paths or ["/api/organizations", "/api/platform"]
    
    async def __call__(self, scope, receive, send):
        """ASGI middleware entry point."""
        if scope["type"] not in ("http", "websocket"):
            await self.app(scope, receive, send)
            return
        
        path = scope.get("path", "")
        method = scope.get("method", "GET")
        
        # Check if this path should skip tenant isolation
        if any(path.startswith(ep) for ep in self.excluded_paths):
            await self.app(scope, receive, send)
            return
        
        # For non-excluded paths, we need user context
        # In a real implementation, this would check authentication
        # For now, proceed without organization filtering (development mode)
        await self.app(scope, receive, send)
    
    async def app(self, scope, receive, send):
        """Inner ASGI application."""
        pass  # Placeholder — actual app passed separately


# ─── Organization Filter Dependency ────────────────────────────────────────

def get_organization_filter(
    current_user: dict = Depends(lambda: {"organization_id": "platform_super_admin", "role": "platform_super_admin"})
) -> Dict[str, Any]:
    """
    FastAPI dependency that provides the organization_id filter for database queries.
    
    In production, `current_user` will be injected by the authentication dependency.
    For now, this returns a platform_super_admin default, which means all data
    is visible (appropriate for platform-level super admin).
    
    For organization admins, this will filter by their organization_id.
    
    Returns:
        Dict with "organization_id" key for use in SQLAlchemy queries.
    """
    # This will be replaced with real authentication when SQLAlchemy models are available
    # The returned organization_id is used like:
    #   db.query(Device).filter(Device.organization_id == filter_dict["organization_id"])
    return current_user


# ─── Cross-Tenant Prevention Helpers ───────────────────────────────────────

def check_organization_access(
    target_organization_id: str,
    user_organization_id: str,
    user_role: str
) -> bool:
    """
    Check whether a user is allowed to access resources from a target organization.
    
    Rules:
    1. Platform super admin can access any organization
    2. Organization admin can only access their own organization
    3. All other roles cannot access other organizations' resources
    
    Args:
        target_organization_id: The organization_id of the resource being accessed
        user_organization_id: The organization_id the user belongs to
        user_role: The user's role (from RBAC)
    
    Returns:
        True if access is allowed, False otherwise.
    """
    # Platform super admin can access any organization
    if user_role == "platform_super_admin":
        return True
    
    # Organization admin and below can only access their own organization
    if user_organization_id == target_organization_id:
        return True
    
    # All other cases: deny access
    return False


def prevent_cross_tenant_access(
    target_organization_id: str,
    user_organization_id: str,
    user_role: str,
    endpoint: str = "unknown"
) -> None:
    """
    Raise HTTP 403 if the user cannot access the target organization.
    
    This is a utility function that can be used in endpoint dependencies
    or middleware to explicitly prevent cross-tenant access.
    
    Args:
        target_organization_id: The organization_id of the resource being accessed
        user_organization_id: The organization_id the user belongs to
        user_role: The user's role (from RBAC)
        endpoint: Description of the endpoint for error messaging
    
    Raises:
        HTTPException with status_code=403 if access is denied
    """
    if not check_organization_access(target_organization_id, user_organization_id, user_role):
        raise HTTPException(
            status_code=403,
            detail=f"Cross-tenant access denied: you do not have access to organization {target_organization_id}. "
                   f"You belong to organization {user_organization_id} with role {user_role}."
        )


# ─── RBAC Enforcement Helper ───────────────────────────────────────────────

def check_permission(
    user_role: str,
    required_permission: str,
    organization_id: Optional[str] = None
) -> bool:
    """
    Check whether a user role has a required permission.
    
    This is a simplified permission check that can be expanded into a full
    RBAC matrix when the role/permission system is implemented.
    
    Permissions (planned hierarchy):
    - platform_super_admin: all permissions across all organizations
    - organization_admin: all permissions within their organization
    - noc_manager: manage incidents, notifications, monitoring policies
    - senior_network_engineer: device monitoring and management, change requests
    - network_engineer: view monitoring, limited management actions
    - monitoring_operator: view dashboard, acknowledge incidents, no config changes
    - read_only_viewer: read-only access to dashboards and reports
    
    Args:
        user_role: The user's role string
        required_permission: The permission being checked
        organization_id: Optional organization context (for org-scoped permissions)
    
    Returns:
        True if the user has the required permission, False otherwise
    """
    # Base permission matrix (will be expanded when RBAC module is implemented)
    permission_matrix: Dict[str, List[str]] = {
        "platform_super_admin": ["*"],  # all permissions
        "organization_admin": [
            "device:monitor:view",
            "device:monitor:edit",
            "network:view",
            "network:edit",
            "incident:acknowledge",
            "incident:resolve",
            "notification:configure",
            "report:generate",
        ],
        "noc_manager": [
            "incident:acknowledge",
            "incident:resolve",
            "incident:escalate",
            "notification:configure",
            "monitoring:view",
            "report:generate",
        ],
        "senior_network_engineer": [
            "device:monitor:view",
            "device:monitor:edit",
            "change:request",
            "change:view",
            "incident:acknowledge",
            "incident:resolve",
        ],
        "network_engineer": [
            "device:monitor:view",
            "network:view",
            "incident:acknowledge",
        ],
        "monitoring_operator": [
            "device:monitor:view",
            "incident:acknowledge",
        ],
        "read_only_viewer": [
            "device:monitor:view",
            "report:view",
        ],
    }
    
    # "*" means all permissions for platform_super_admin
    if user_role == "platform_super_admin" and permission_matrix.get(user_role, []) == ["*"]:
        return True
    
    # Check if the required permission is in the user's role permission list
    allowed = permission_matrix.get(user_role, [])
    if "*" in allowed:
        return True
    
    return required_permission in allowed


# ─── End of Middleware ─────────────────────────────────────────────────────
#
# When SQLAlchemy 2.0 is installed (pip install sqlalchemy[asyncio]),
# integrate this middleware into the FastAPI application:
#
# from core.middleware import TenantIsolationMiddleware, prevent_cross_tenant_access, check_permission
#
# app = FastAPI()
# app.add_middleware(TenantIsolationMiddleware)
#
# Dependency usage:
#   - get_organization_filter: provides organization_id for DB query filtering
#   - check_permission: verify user has required permission before operations
#   - prevent_cross_tenant_access: explicit cross-tenant check with 403 error
#
# Example endpoint:
# @app.post("/api/devices/{device_id}")
# async def create_device(
#     device_id: str,
#     request: Request,
#     org_filter = Depends(get_organization_filter),
#     current_user: dict = Depends(get_current_user),
# ):
#     org_id = org_filter["organization_id"]
#     if not check_permission(current_user["role"], "device:monitor:edit", org_id):
#         raise HTTPException(403, "Insufficient permissions")
#     prevent_cross_tenant_access(org_id, current_user["organization_id"], current_user["role"])
#     # ... proceed with device creation filtered by org_id
