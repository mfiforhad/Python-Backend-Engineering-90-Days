from uuid import uuid4

from sqlalchemy import func, select

from app.models import User


def test_create_user_rolls_back(db_session):
    user = User(
        id=uuid4(),
        email="rollback@example.com",
        hashed_password="x",
        display_name="Rollback",
        is_active=True,
    )
    db_session.add(user)
    db_session.flush()
    assert db_session.get(User, user.id) is not None


def test_user_from_previous_test_is_gone(db_session):
    row = db_session.execute(
        select(func.count()).select_from(User).where(User.email == "rollback@example.com")
    ).scalar_one()
    assert row == 0
