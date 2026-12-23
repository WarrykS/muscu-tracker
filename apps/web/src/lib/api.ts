import {
  muscuCreatePushSubscription,
  muscuCreateSession,
  muscuCreateSet,
  muscuDeletePushSubscription,
  muscuDeleteSet,
  muscuExportGoogleDrive,
  muscuGenerateSession,
  muscuGetProfile,
  muscuGetPushPublicKey,
  muscuGetSession,
  muscuGetStats,
  muscuListSessions,
  muscuPutProfile,
  muscuUpdateSet,
} from "@/api/generated/sdk.gen";
import type {
  ExportIn,
  ProfileIn,
  PushSubscriptionIn,
  SessionIn,
  SetIn,
  SetPatch,
} from "@/api/generated/types.gen";
import { unwrap } from "@/api/unwrap";

export const api = {
  getProfile: () => unwrap(muscuGetProfile({ throwOnError: true })),
  putProfile: (body: ProfileIn) => unwrap(muscuPutProfile({ body, throwOnError: true })),
  generateSession: (body: ProfileIn) =>
    unwrap(muscuGenerateSession({ body, throwOnError: true })),
  createSession: (body: SessionIn) =>
    unwrap(muscuCreateSession({ body, throwOnError: true })),
  listSessions: () => unwrap(muscuListSessions({ throwOnError: true })),
  getSession: (sessionId: number) =>
    unwrap(muscuGetSession({ path: { session_id: sessionId }, throwOnError: true })),
  createSet: (sessionId: number, exerciseId: number, body: SetIn) =>
    unwrap(
      muscuCreateSet({
        path: { session_id: sessionId, exercise_id: exerciseId },
        body,
        throwOnError: true,
      })
    ),
  updateSet: (setId: number, body: SetPatch) =>
    unwrap(muscuUpdateSet({ path: { set_id: setId }, body, throwOnError: true })),
  deleteSet: (setId: number) =>
    unwrap(muscuDeleteSet({ path: { set_id: setId }, throwOnError: true })),
  getStats: () => unwrap(muscuGetStats({ throwOnError: true })),
  getPushPublicKey: () => unwrap(muscuGetPushPublicKey({ throwOnError: true })),
  createPushSubscription: (body: PushSubscriptionIn) =>
    unwrap(muscuCreatePushSubscription({ body, throwOnError: true })),
  deletePushSubscription: (subscriptionId: number) =>
    unwrap(
      muscuDeletePushSubscription({
        path: { subscription_id: subscriptionId },
        throwOnError: true,
      })
    ),
  exportGoogleDrive: (body: ExportIn) =>
    unwrap(muscuExportGoogleDrive({ body, throwOnError: true })),
};
