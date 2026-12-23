import type { ProfileIn } from "@/api/generated/types.gen";

interface ProfileFormProps {
  value: ProfileIn;
  onChange: (value: ProfileIn) => void;
  onSubmit: () => void;
  saving: boolean;
}

export const ProfileForm = ({ value, onChange, onSubmit, saving }: ProfileFormProps) => (
  <form
    className="grid gap-4"
    onSubmit={(event) => {
      event.preventDefault();
      onSubmit();
    }}
  >
    <label className="grid gap-1 text-sm">
      <span>Objectif</span>
      <input
        className="rounded border px-3 py-2"
        value={value.goal ?? ""}
        onChange={(event) => onChange({ ...value, goal: event.target.value })}
      />
    </label>
    <label className="grid gap-1 text-sm">
      <span>Niveau</span>
      <select
        className="rounded border px-3 py-2"
        value={value.level ?? "intermediaire"}
        onChange={(event) =>
          onChange({ ...value, level: event.target.value as ProfileIn["level"] })
        }
      >
        <option value="debutant">Débutant</option>
        <option value="intermediaire">Intermédiaire</option>
        <option value="avance">Avancé</option>
      </select>
    </label>
    <label className="grid gap-1 text-sm">
      <span>Matériel (séparé par des virgules)</span>
      <input
        className="rounded border px-3 py-2"
        value={(value.equipment ?? []).join(", ")}
        onChange={(event) =>
          onChange({
            ...value,
            equipment: event.target.value
              .split(",")
              .map((item) => item.trim())
              .filter(Boolean),
          })
        }
      />
    </label>
    <label className="grid gap-1 text-sm">
      <span>Contraintes, douleurs ou blessures</span>
      <textarea
        className="rounded border px-3 py-2"
        rows={3}
        value={value.constraints ?? ""}
        onChange={(event) => onChange({ ...value, constraints: event.target.value })}
      />
    </label>
    <div className="grid grid-cols-2 gap-4">
      <label className="grid gap-1 text-sm">
        <span>Séances par semaine</span>
        <input
          type="number"
          min={1}
          max={7}
          className="rounded border px-3 py-2"
          value={value.sessions_per_week ?? 3}
          onChange={(event) =>
            onChange({ ...value, sessions_per_week: Number(event.target.value) })
          }
        />
      </label>
      <label className="grid gap-1 text-sm">
        <span>Fuseau horaire</span>
        <input
          className="rounded border px-3 py-2"
          value={value.timezone ?? "Europe/Paris"}
          onChange={(event) => onChange({ ...value, timezone: event.target.value })}
        />
      </label>
    </div>
    <label className="flex items-center gap-2 text-sm">
      <input
        type="checkbox"
        checked={value.reminder_enabled ?? true}
        onChange={(event) => onChange({ ...value, reminder_enabled: event.target.checked })}
      />
      Activer les rappels
    </label>
    <button
      type="submit"
      disabled={saving}
      className="rounded bg-black px-4 py-2 text-white disabled:opacity-50"
    >
      {saving ? "Enregistrement…" : "Enregistrer le profil"}
    </button>
  </form>
);
