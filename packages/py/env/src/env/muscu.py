from typing import Annotated

from env import BaseEnv, WorkspaceSecret


class Env(BaseEnv):
    muscu_model: str = "mistral-medium-latest"
    vapid_private_key: Annotated[str | None, WorkspaceSecret()] = None
    vapid_subject: str = "mailto:muscu-tracker@example.com"


env = Env()
