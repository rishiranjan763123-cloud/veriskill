"""Create a college and its first officer. Usage: python scripts/create_tenant.py "Name" slug officer@email "Officer Name" password"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.core.permissions import Role  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.core.tenancy import bind_tenant  # noqa: E402
from app.db.session import SessionLocal  # noqa: E402
from app.models.tenant import Tenant  # noqa: E402
from app.models.user import User  # noqa: E402

if __name__ == "__main__":
    if len(sys.argv) != 6:
        sys.exit(__doc__)
    name, slug, email, officer_name, password = sys.argv[1:]
    with SessionLocal() as db:
        bind_tenant(db, None, bypass=True)
        tenant = Tenant(name=name, slug=slug)
        db.add(tenant)
        db.flush()
        db.add(User(tenant_id=tenant.id, role=Role.OFFICER, email=email.lower(), full_name=officer_name, password_hash=hash_password(password)))
        db.commit()
        print(f"Created tenant {tenant.id}")
