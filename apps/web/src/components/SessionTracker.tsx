import { useState } from "react";

import type { ExerciseOut, SessionDetailOut, SetIn } from "@/api/generated/types.gen";

interface SessionTrackerProps {
  session: SessionDetailOut;
  onCreateSet: (sessionId: number, exerciseId: number, body: SetIn) => void;
  onDeleteSet: (setId: number) => void;
  onExport: () => void;
  creating: boolean;
  deleting: boolean;
  exporting: boolean;
  exportMessage: string | null;
}

const SetForm = ({
  sessionId,
  exercise,
  onCreate,
  creating,
}: {
  sessionId: number;
  exercise: ExerciseOut;
  onCreate: (sessionId: number, exerciseId: number, body: SetIn) => void;
  creating: boolean;
}) => {
  const [reps, setReps] = useState(exercise.target_reps ?? 10);
  const [weight, setWeight] = useState(exercise.target_weight ?? 0);
  const setNumber = (exercise.sets?.length ?? 0) + 1;

  return (
    <form
      className="mt-2 flex flex-wrap items-end gap-2 text-sm"
      onSubmit={(event) => {
        event.preventDefault();
        onCreate(sessionId, exercise.id, {
          set_number: setNumber,
          reps,
          weight,
          completed_at: new Date().toISOString(),
        });
      }}
    >
      <span className="w-full text-xs text-gray-500">Série {setNumber}</span>
      <label>
        Répétitions
        <input
          type="number"
          min={0}
          className="ml-1 w-20 rounded border px-2 py-1"
          value={reps}
          onChange={(event) => setReps(Number(event.target.value))}
        />
      </label>
      <label>
        Charge (kg)
        <input
          type="number"
          min={0}
          step="0.5"
          className="ml-1 w-24 rounded border px-2 py-1"
          value={weight}
          onChange={(event) => setWeight(Number(event.target.value))}
        />
      </label>
      <button
        type="submit"
        disabled={creating}
        className="rounded bg-black px-3 py-1 text-white disabled:opacity-50"
      >
        {creating ? "…" : "Ajouter la série"}
      </button>
    </form>
  );
};

export const SessionTracker = ({
  session,
  onCreateSet,
  onDeleteSet,
  onExport,
  creating,
  deleting,
  exporting,
  exportMessage,
}: SessionTrackerProps) => (
  <section className="grid gap-4 rounded-lg border p-4">
    <div className="flex flex-wrap items-center justify-between gap-3">
      <div>
        <h2 className="text-xl font-semibold">{session.title}</h2>
        {session.goal ? <p className="text-sm text-gray-600">{session.goal}</p> : null}
      </div>
      <button
        type="button"
        className="rounded border px-3 py-1 text-sm disabled:opacity-50"
        disabled={exporting || Boolean(session.drive_file_id)}
        onClick={onExport}
      >
        {session.drive_file_id
          ? "Exportée sur Drive"
          : exporting
            ? "Export…"
            : "Exporter sur Google Drive"}
      </button>
    </div>
    {exportMessage ? <p className="text-sm text-gray-600">{exportMessage}</p> : null}
    <div className="grid gap-4">
      {(session.exercises ?? []).map((exercise) => (
        <article key={exercise.id} className="rounded border p-3">
          <h3 className="font-medium">{exercise.name}</h3>
          <p className="text-sm text-gray-600">
            Cible : {exercise.target_sets ?? 3} × {exercise.target_reps ?? 10}
            {exercise.target_weight !== null && exercise.target_weight !== undefined
              ? ` · ${exercise.target_weight} kg`
              : ""}
            {exercise.rest_seconds !== undefined ? ` · repos ${exercise.rest_seconds} s` : ""}
          </p>
          <ul className="mt-2 grid gap-1 text-sm">
            {(exercise.sets ?? []).map((entry) => (
              <li key={entry.id} className="flex items-center justify-between gap-2">
                <span>
                  Série {entry.set_number} : {entry.reps} répétitions × {entry.weight} kg
                </span>
                <button
                  type="button"
                  className="text-red-700 disabled:opacity-50"
                  disabled={deleting}
                  onClick={() => onDeleteSet(entry.id)}
                >
                  Supprimer
                </button>
              </li>
            ))}
          </ul>
          <SetForm
            sessionId={session.id}
            exercise={exercise}
            onCreate={onCreateSet}
            creating={creating}
          />
        </article>
      ))}
    </div>
  </section>
);
