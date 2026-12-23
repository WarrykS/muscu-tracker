import json
from datetime import timedelta
from typing import Literal

import mistralai.workflows as workflows
from pydantic import BaseModel

with workflows.workflow.unsafe.imports_passed_through():
    from db.engine import get_session_maker
    from db.models.muscu import PushSubscription
    from sqlmodel import select


class ReminderInput(BaseModel):
    message: str = "C’est l’heure de ta séance de musculation !"


class ReminderOutput(BaseModel):
    total: int
    sent: int = 0
    expired: int = 0
    not_configured: int = 0


class PushSubscriptionData(BaseModel):
    id: int
    endpoint: str
    p256dh: str
    auth: str


@workflows.activity(
    name="muscu-load-push-subscriptions",
    start_to_close_timeout=timedelta(seconds=15),
    retry_policy_max_attempts=3,
)
async def load_push_subscriptions() -> list[PushSubscriptionData]:
    async with get_session_maker()() as db:
        subscriptions = list((await db.execute(select(PushSubscription))).scalars())
        result: list[PushSubscriptionData] = []
        for subscription in subscriptions:
            assert subscription.id is not None
            result.append(
                PushSubscriptionData(
                    id=subscription.id,
                    endpoint=subscription.endpoint,
                    p256dh=subscription.p256dh,
                    auth=subscription.auth,
                )
            )
        return result


@workflows.activity(
    name="muscu-send-iphone-push",
    start_to_close_timeout=timedelta(seconds=20),
    retry_policy_max_attempts=2,
)
async def send_iphone_push(subscription: PushSubscriptionData, message: str) -> Literal["sent", "expired", "not_configured"]:
    from env.muscu import env as muscu_env
    import structlog

    logger = structlog.get_logger("muscu.reminders")
    if not muscu_env.vapid_private_key:
        logger.warning("vapid_private_key_missing")
        return "not_configured"

    def send() -> Literal["sent", "expired"]:
        from pywebpush import WebPushException, webpush

        try:
            webpush(
                subscription_info={
                    "endpoint": subscription.endpoint,
                    "keys": {"p256dh": subscription.p256dh, "auth": subscription.auth},
                },
                data=json.dumps({"title": "Muscu Tracker", "body": message}),
                headers={"TTL": "86400"},
                vapid_private_key=muscu_env.vapid_private_key,
                vapid_claims={"sub": muscu_env.vapid_subject},
            )
            return "sent"
        except WebPushException as error:
            status_code = getattr(error.response, "status_code", None)
            if status_code in {404, 410}:
                return "expired"
            raise

    import asyncio

    return await asyncio.to_thread(send)


@workflows.activity(
    name="muscu-delete-expired-push-subscription",
    start_to_close_timeout=timedelta(seconds=15),
    retry_policy_max_attempts=3,
)
async def delete_expired_push_subscription(subscription_id: int) -> None:
    async with get_session_maker()() as db:
        subscription = await db.get(PushSubscription, subscription_id)
        if subscription is not None:
            await db.delete(subscription)
            await db.commit()


@workflows.workflow.define(name="iphone_reminders")
class IphoneRemindersWorkflow:
    @workflows.workflow.entrypoint
    async def run(self, data: ReminderInput) -> ReminderOutput:
        subscriptions = await load_push_subscriptions()
        output = ReminderOutput(total=len(subscriptions))
        for subscription in subscriptions:
            result = await send_iphone_push(subscription, data.message)
            if result == "sent":
                output.sent += 1
            elif result == "expired":
                await delete_expired_push_subscription(subscription.id)
                output.expired += 1
            else:
                output.not_configured += 1
        return output
