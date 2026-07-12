from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine, select

from trawl_cloud.models import ProviderCredential, RoutingPolicy, User


def test_user_credential_and_routing_policy_persist():
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    SQLModel.metadata.create_all(engine)

    with Session(engine) as session:
        user = User(email="dev@trawl.dev", token_hash="hash")
        session.add(user)
        session.commit()
        session.refresh(user)
        session.add(
            ProviderCredential(
                user_id=user.id,
                provider="exa",
                ciphertext="ciphertext",
                enabled=True,
            )
        )
        session.add(RoutingPolicy(user_id=user.id, order_json='["exa"]'))
        session.commit()

    with Session(engine) as session:
        credential = session.exec(
            select(ProviderCredential).where(ProviderCredential.provider == "exa")
        ).one()
        policy = session.exec(select(RoutingPolicy)).one()

    assert credential.ciphertext == "ciphertext"
    assert policy.order_json == '["exa"]'
