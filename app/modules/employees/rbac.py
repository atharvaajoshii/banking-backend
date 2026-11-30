"""Default roles and permissions."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.employees.models import Permission, Role, RolePermission

DEFAULT_PERMISSIONS = [
    ("bank.manage", "Manage bank configuration"),
    ("employees.manage", "Manage bank employees"),
    ("roles.manage", "Manage roles and permissions"),
    ("customers.manage", "Manage customers"),
    ("accounts.manage", "Manage accounts"),
    ("transactions.create", "Create transactions"),
    ("transactions.approve", "Approve transactions"),
    ("transactions.view", "View transactions"),
    ("reports.view", "View banking reports"),
    ("audit.view", "View audit logs"),
]

DEFAULT_ROLES = {
    "BANK_ADMIN": [
        "bank.manage",
        "employees.manage",
        "roles.manage",
        "customers.manage",
        "accounts.manage",
        "transactions.create",
        "transactions.approve",
        "transactions.view",
        "reports.view",
        "audit.view",
    ],
    "BRANCH_MANAGER": [
        "employees.manage",
        "customers.manage",
        "accounts.manage",
        "transactions.create",
        "transactions.approve",
        "transactions.view",
        "reports.view",
    ],
    "TELLER": [
        "customers.manage",
        "accounts.manage",
        "transactions.create",
        "transactions.view",
    ],
    "AUDITOR": [
        "transactions.view",
        "reports.view",
        "audit.view",
    ],
}


async def seed_default_roles(
    db: AsyncSession,
    tenant_id,
) -> None:
    """Create default roles and permissions for a bank."""

    permissions = {}

    for code, description in DEFAULT_PERMISSIONS:
        result = await db.execute(
            select(Permission).where(Permission.code == code)
        )
        permission = result.scalar_one_or_none()

        if not permission:
            permission = Permission(code=code, description=description)
            db.add(permission)
            await db.flush()

        permissions[code] = permission

    for role_name, permission_codes in DEFAULT_ROLES.items():
        result = await db.execute(
            select(Role).where(
                Role.tenant_id == tenant_id,
                Role.name == role_name,
            )
        )
        role = result.scalar_one_or_none()

        if not role:
            role = Role(
                tenant_id=tenant_id,
                name=role_name,
                description=f"Default {role_name.replace('_', ' ').title()} role",
            )
            db.add(role)
            await db.flush()

        for code in permission_codes:
            permission = permissions[code]

            result = await db.execute(
                select(RolePermission).where(
                    RolePermission.role_id == role.id,
                    RolePermission.permission_id == permission.id,
                )
            )

            if not result.scalar_one_or_none():
                db.add(
                    RolePermission(
                        role_id=role.id,
                        permission_id=permission.id,
                    )
                )

    await db.flush()