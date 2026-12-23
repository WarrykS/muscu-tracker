import { useEffect, useState } from "react";

import { api } from "@/lib/api";

const urlBase64ToUint8Array = (base64String: string): Uint8Array => {
  const padding = "=".repeat((4 - (base64String.length % 4)) % 4);
  const base64 = (base64String + padding).replace(/-/g, "+").replace(/_/g, "/");
  const rawData = window.atob(base64);
  return Uint8Array.from([...rawData].map((char) => char.charCodeAt(0)));
};

const message = (error: unknown) => (error instanceof Error ? error.message : "Action impossible.");

export const PushSettings = () => {
  const [status, setStatus] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if ("serviceWorker" in navigator) {
      navigator.serviceWorker.register("/sw.js").catch(() => undefined);
    }
  }, []);

  const enable = async () => {
    setBusy(true);
    setStatus(null);
    try {
      if (!("serviceWorker" in navigator) || !("PushManager" in window)) {
        throw new Error("Les notifications push ne sont pas disponibles sur ce navigateur.");
      }
      const permission = await Notification.requestPermission();
      if (permission !== "granted") {
        throw new Error("Autorise les notifications dans ton navigateur.");
      }
      const registration = await navigator.serviceWorker.register("/sw.js");
      const { public_key: publicKey } = await api.getPushPublicKey();
      let subscription = await registration.pushManager.getSubscription();
      if (!subscription) {
        subscription = await registration.pushManager.subscribe({
          userVisibleOnly: true,
          applicationServerKey: urlBase64ToUint8Array(publicKey),
        });
      }
      const json = subscription.toJSON();
      if (!json.endpoint || !json.keys) {
        throw new Error("Abonnement push incomplet.");
      }
      await api.createPushSubscription({
        endpoint: json.endpoint,
        keys: json.keys,
        user_agent: navigator.userAgent,
      });
      setStatus("Rappels activés sur cet appareil.");
    } catch (error) {
      setStatus(message(error));
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="grid gap-3 rounded-lg border p-4">
      <h2 className="text-lg font-semibold">Rappels iPhone</h2>
      <p className="text-sm text-gray-600">
        Sur iPhone, ajoute d’abord l’application à l’écran d’accueil depuis Safari, puis active les
        rappels.
      </p>
      <button
        type="button"
        className="justify-self-start rounded bg-black px-4 py-2 text-white disabled:opacity-50"
        disabled={busy}
        onClick={enable}
      >
        {busy ? "Activation…" : "Activer les rappels sur cet appareil"}
      </button>
      {status ? <p className="text-sm text-gray-700">{status}</p> : null}
    </section>
  );
};
