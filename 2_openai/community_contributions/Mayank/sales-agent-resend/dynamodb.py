import os
from aiobotocore.session import get_session
from openai_agents_session import DynamoDBSession

TABLE_NAME = os.environ.get("DYNAMODB_TABLE", "name of the table")
REGION = os.environ.get("AWS_REGION", "the region needed here")
TTL_SECONDS = 604800  # 7 days


async def make_session(session_id: str):
    """
    Create a DynamoDBSession for the given session_id.
    Caller must use it inside an async context and close the client afterwards.
    Returns (session, client) so the caller can close the client.
    """
    boto_session = get_session()
    client = await boto_session.create_client("dynamodb", region_name=REGION).__aenter__()
    session = DynamoDBSession(
        session_id=session_id,
        dynamodb_client=client,
        table_name=TABLE_NAME,
        ttl_seconds=TTL_SECONDS,
    )
    return session, client


async def close_client(client):
    await client.__aexit__(None, None, None)