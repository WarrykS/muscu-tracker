import { useEffect, useState } from "react";

import type { GeneratedSession, SessionIn } from "@/api/generated/types.gen";

interface SessionEditorProps {
  session: GeneratedSession;
  onSave: (session: SessionIn) => void;
  onCancel: () => void;
  saving: boolean;
}

export const SessionEditor = ({ session, onSave, onCancel, saving }: SessionEditorProps) => {
  const [draft, setDraft] = useState<GeneratedSession>(session);

  useEffect(() => setDraft(session), [session]);

  const updateExercise = (index: number, patch: Partial<GeneratedSession["exercises"][number]>) => {
    setDraft((current) => ({
      ...current,
      exercises: current.exercises.map((exercise, position) =>
        position === index ? { ...exercise, ...patch } : exercise
      ),
    }));
  };

  const save = () => {
    const payload: SessionIn = {
      title: draft.title,
      goal: draft.goal,
      scheduled_for: draft.scheduled_for,
      exercises: draft.exercises,
    };
    onSave(payload);
  };

  return (
    <section className="grid gap-4 rounded-lg border p-4">
      <div className="flex items-center justify-between gap-4">
        <h2 className="text-xl font-semibold">Réviser la séance générée</h2>
        <button type="button" className="text-sm underline" onClick={onCancel}>
          Annuler
        </button>
      </div>
      {draft.safety_note ? <p className="text-sm text-amber-700">{draft.safety_note}</p> : null}
      <label className="grid gap-1 text-sm">
        <span>Titre</span>
        <input
          className="rounded border px-3 py-2"
          value={draft.title}
          onChange={(event) => setDraft({ ...draft, title: event.target.value })}
        />
      </label>
      <label className="grid gap-1 text-sm">
        <span>Objectif de la séance</span>
        <input
          className="rounded border px-3 py-2"
          value={draft.goal ?? ""}
          onChange={(event) => setDraft({ ...draft, goal: event.target.value })}
        />
      </label>
      <div className="grid gap-3">
        {draft.exercises.map((exercise, index) => (
          <fieldset key={index} className="grid gap-2 rounded border p-3">
            <legend className="px-1 text-sm font-medium">Exercice {index + 1}</legend>
            <input
              aria-label="Nom de l’exercice"
              className="rounded border px-3 py-2"
              value={exercise.name}
              onChange={(event) => updateExercise(index, { name: event.target.value })}
            />
            <div className="grid grid-cols-2 gap-2 text-sm md:grid-cols-4">
              <label>
                Séries
                <input
                  type="number"
                  min={1}
                  className="mt-1 w-full rounded border px-2 py-1"
                  value={exercise.target_sets ?? 3}
                  onChange={(event) =>
                    updateExercise(index, { target_sets: Number(event.target.value) })
                  }
                />
              </label>
              <label>
                Répétitions
                <input
                  type="number"
                  min={1}
                  className="mt-1 w-full rounded border px-2 py-1"
                  value={exercise.target_reps ?? 10}
                  onChange={(event) =>
                    updateExercise(index, { target_reps: Number(event.target.value) })
                  }
                />
              </label>
              <label>
                Charge (kg)
                <input
                  type="number"
                  min={0}
                  step="0.5"
                  className="mt-1 w-full rounded border px-2 py-1"
                  value={exercise.target_weight ?? ""}
                  onChange={(event) =>
                    updateExercise(index, {
                      target_weight: event.target.value === "" ? null : Number(event.target.value),
                    })
                  }
                />
              </label>
              <label>
                Repos (s)
                <input
                  type="number"
                  min={0}
                  className="mt-1 w-full rounded border px-2 py-1"
                  value={exercise.rest_seconds ?? 90}
                  onChange={(event) =>
                    updateExercise(index, { rest_seconds: Number(event.target.value) })
                  }
                />
              </label>
            </div>
            <button
              type="button"
              className="justify-self-start text-sm text-red-700"
              onClick={() =>
                setDraft((current) => ({
                  ...current,
                  exercises: current.exercises.filter((_, position) => position !== index),
                }))
              }
            >
              Retirer
            </button>
          </fieldset>
        ))}
      </div>
      <button
        type="button"
        className="justify-self-start rounded border px-3 py-1 text-sm"
        onClick={() =>
          setDraft((current) => ({
            ...current,
            exercises: [
              ...current.exercises,
              {
                name: "Nouvel exercice",
                muscle_group: "",
                target_sets: 3,
                target_reps: 10,
                target_weight: null,
                rest_seconds: 90,
                notes: null,
              },
            ],
          }))
        }
      >
        + Ajouter un exercice
      </button>
      <button
        type="button"
        disabled={saving || draft.exercises.length === 0}
        className="rounded bg-black px-4 py-2 text-white disabled:opacity-50"
        onClick={save}
      >
        {saving ? "Enregistrement…" : "Valider et enregistrer la séance"}
      </button>
    </section>
  );
};
