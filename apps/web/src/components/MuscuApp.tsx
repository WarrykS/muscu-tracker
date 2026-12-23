import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";

import type {
  GeneratedSession,
  ProfileIn,
  SessionIn,
  SetIn,
} from "@/api/generated/types.gen";
import { api } from "@/lib/api";

import { ProfileForm } from "./ProfileForm";
import { PushSettings } from "./PushSettings";
import { SessionEditor } from "./SessionEditor";
import { SessionTracker } from "./SessionTracker";
import { StatsPanel } from "./StatsPanel";

type Tab = "seance" | "historique" | "progression" | "reglages";

const DEFAULT_PROFILE: ProfileIn = {
  goal: "Prise de muscle",
  level: "intermediaire",
  equipment: [],
  constraints: "",
  sessions_per_week: 3,
  reminder_enabled: true,
  timezone: "Europe/Paris",
};

const errorText = (error: unknown) =>
  error instanceof Error ? error.message : "Une erreur est survenue.";

export const MuscuApp = () => {
  const queryClient = useQueryClient();
  const [tab, setTab] = useState<Tab>("seance");
  const [profileDraft, setProfileDraft] = useState<ProfileIn>(DEFAULT_PROFILE);
  const [generated, setGenerated] = useState<GeneratedSession | null>(null);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [exportMessage, setExportMessage] = useState<string | null>(null);

  const profileQuery = useQuery({ queryKey: ["profile"], queryFn: api.getProfile });
  const sessionsQuery = useQuery({ queryKey: ["sessions"], queryFn: api.listSessions });
  const statsQuery = useQuery({ queryKey: ["stats"], queryFn: api.getStats });

  useEffect(() => {
    if (profileQuery.data) setProfileDraft(profileQuery.data);
  }, [profileQuery.data]);

  useEffect(() => {
    if (selectedId === null && sessionsQuery.data?.length) {
      setSelectedId(sessionsQuery.data[0].id);
    }
  }, [sessionsQuery.data, selectedId]);

  useEffect(() => setExportMessage(null), [selectedId]);

  const refresh = () => {
    void queryClient.invalidateQueries({ queryKey: ["sessions"] });
    void queryClient.invalidateQueries({ queryKey: ["stats"] });
  };

  const saveProfile = useMutation({
    mutationFn: api.putProfile,
    onSuccess: (profile) => {
      setProfileDraft(profile);
      void queryClient.invalidateQueries({ queryKey: ["profile"] });
    },
  });
  const generate = useMutation({
    mutationFn: api.generateSession,
    onSuccess: (session) => {
      setGenerated(session);
      setTab("seance");
    },
  });
  const createSession = useMutation({
    mutationFn: api.createSession,
    onSuccess: (session) => {
      setGenerated(null);
      setSelectedId(session.id);
      refresh();
    },
  });
  const createSet = useMutation({
    mutationFn: ({
      sessionId,
      exerciseId,
      body,
    }: {
      sessionId: number;
      exerciseId: number;
      body: SetIn;
    }) => api.createSet(sessionId, exerciseId, body),
    onSuccess: refresh,
  });
  const deleteSet = useMutation({ mutationFn: api.deleteSet, onSuccess: refresh });
  const exportDrive = useMutation({
    mutationFn: api.exportGoogleDrive,
    onSuccess: (result) => {
      setExportMessage(
        result.status === "exported"
          ? "Cette séance a déjà été exportée."
          : "Export Google Drive démarré."
      );
      refresh();
    },
    onError: (error) => setExportMessage(errorText(error)),
  });

  const selectedSession = sessionsQuery.data?.find((session) => session.id === selectedId) ?? null;
  const currentProfile = profileQuery.data ?? profileDraft;

  return (
    <main className="mx-auto grid max-w-5xl gap-6 p-4 md:p-8">
      <header className="grid gap-2">
        <h1 className="text-3xl font-bold">Muscu Tracker</h1>
        <p className="text-gray-600">
          Génère tes séances, suis tes séries et progresse.
        </p>
      </header>
      <nav className="flex flex-wrap gap-2" aria-label="Sections">
        {(
          [
            ["seance", "Séance"],
            ["historique", "Historique"],
            ["progression", "Progression"],
            ["reglages", "Réglages"],
          ] as const
        ).map(([id, label]) => (
          <button
            key={id}
            type="button"
            className={`rounded px-3 py-1 text-sm ${tab === id ? "bg-black text-white" : "border"}`}
            onClick={() => setTab(id)}
          >
            {label}
          </button>
        ))}
      </nav>

      {(profileQuery.isError || sessionsQuery.isError || statsQuery.isError) && (
        <p className="rounded border border-red-300 p-3 text-sm text-red-700">
          {errorText(profileQuery.error ?? sessionsQuery.error ?? statsQuery.error)}
        </p>
      )}

      {tab === "seance" && (
        <section className="grid gap-4">
          <div className="rounded-lg border p-4">
            <h2 className="text-lg font-semibold">Ton profil</h2>
            <p className="text-sm text-gray-600">
              {currentProfile.goal} · {currentProfile.level} ·{" "}
              {(currentProfile.equipment ?? []).join(", ") || "matériel libre"}
            </p>
            <button
              type="button"
              className="mt-2 text-sm underline"
              onClick={() => setTab("reglages")}
            >
              Modifier le profil
            </button>
          </div>
          <button
            type="button"
            className="justify-self-start rounded bg-black px-4 py-2 text-white disabled:opacity-50"
            disabled={generate.isPending}
            onClick={() => generate.mutate(currentProfile)}
          >
            {generate.isPending ? "Génération…" : "Générer une séance avec IA"}
          </button>
          {generate.isError && (
            <p className="text-sm text-red-700">{errorText(generate.error)}</p>
          )}
          {createSession.isError && (
            <p className="text-sm text-red-700">{errorText(createSession.error)}</p>
          )}
          {generated ? (
            <SessionEditor
              session={generated}
              onSave={(session: SessionIn) => createSession.mutate(session)}
              onCancel={() => setGenerated(null)}
              saving={createSession.isPending}
            />
          ) : (
            <p className="text-sm text-gray-600">
              La séance générée apparaîtra ici pour révision avant enregistrement.
            </p>
          )}
        </section>
      )}

      {tab === "historique" && (
        <section className="grid gap-4 md:grid-cols-[240px_1fr]">
          <aside className="grid content-start gap-2">
            <h2 className="text-lg font-semibold">Séances</h2>
            {(sessionsQuery.data ?? []).length === 0 ? (
              <p className="text-sm text-gray-600">Aucune séance enregistrée.</p>
            ) : (
              (sessionsQuery.data ?? []).map((session) => (
                <button
                  key={session.id}
                  type="button"
                  className={`rounded border p-3 text-left text-sm ${selectedId === session.id ? "border-black" : ""}`}
                  onClick={() => setSelectedId(session.id)}
                >
                  <strong>{session.title}</strong>
                  <span className="block text-xs text-gray-500">
                    {new Date(session.created_at).toLocaleDateString("fr-FR")}
                  </span>
                </button>
              ))
            )}
          </aside>
          <div>
            {selectedSession ? (
              <SessionTracker
                session={selectedSession}
                onCreateSet={(sessionId, exerciseId, body) =>
                  createSet.mutate({ sessionId, exerciseId, body })
                }
                onDeleteSet={(setId) => deleteSet.mutate(setId)}
                onExport={() => exportDrive.mutate({ session_id: selectedSession.id })}
                creating={createSet.isPending}
                deleting={deleteSet.isPending}
                exporting={exportDrive.isPending}
                exportMessage={exportMessage}
              />
            ) : (
              <p className="text-sm text-gray-600">Sélectionne ou génère une séance.</p>
            )}
            {createSet.isError && (
              <p className="mt-2 text-sm text-red-700">{errorText(createSet.error)}</p>
            )}
            {deleteSet.isError && (
              <p className="mt-2 text-sm text-red-700">{errorText(deleteSet.error)}</p>
            )}
          </div>
        </section>
      )}

      {tab === "progression" && (
        <StatsPanel stats={statsQuery.data} loading={statsQuery.isLoading} />
      )}

      {tab === "reglages" && (
        <div className="grid gap-4">
          <section className="rounded-lg border p-4">
            <h2 className="mb-4 text-lg font-semibold">Profil d’entraînement</h2>
            {saveProfile.isError && (
              <p className="mb-2 text-sm text-red-700">{errorText(saveProfile.error)}</p>
            )}
            <ProfileForm
              value={profileDraft}
              onChange={setProfileDraft}
              onSubmit={() => saveProfile.mutate(profileDraft)}
              saving={saveProfile.isPending}
            />
          </section>
          <PushSettings />
        </div>
      )}
    </main>
  );
};
