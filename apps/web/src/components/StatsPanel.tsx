import type { StatsOut } from "@/api/generated/types.gen";

export const StatsPanel = ({ stats, loading }: { stats?: StatsOut; loading: boolean }) => {
  if (loading) return <p>Chargement des statistiques…</p>;
  if (!stats) return <p>Aucune statistique disponible.</p>;

  return (
    <div className="grid gap-6">
      <div className="grid grid-cols-3 gap-3 text-center">
        <div className="rounded border p-3">
          <p className="text-2xl font-semibold">{stats.total_sessions}</p>
          <p className="text-sm text-gray-600">Séances</p>
        </div>
        <div className="rounded border p-3">
          <p className="text-2xl font-semibold">{stats.total_sets}</p>
          <p className="text-sm text-gray-600">Séries</p>
        </div>
        <div className="rounded border p-3">
          <p className="text-2xl font-semibold">{Math.round(stats.total_volume)}</p>
          <p className="text-sm text-gray-600">Volume (kg)</p>
        </div>
      </div>
      <section>
        <h2 className="mb-2 text-lg font-semibold">Records</h2>
        {stats.records.length === 0 ? (
          <p className="text-sm text-gray-600">Enregistre une série pour voir tes records.</p>
        ) : (
          <ul className="grid gap-2">
            {stats.records.map((record) => (
              <li key={record.exercise_name} className="rounded border p-3 text-sm">
                <strong>{record.exercise_name}</strong> : {record.weight} kg × {record.reps} répétitions
              </li>
            ))}
          </ul>
        )}
      </section>
      <section>
        <h2 className="mb-2 text-lg font-semibold">Séries récentes</h2>
        <ul className="grid gap-2 text-sm">
          {stats.recent_sets.map((entry) => (
            <li key={entry.id} className="rounded border p-3">
              <strong>{entry.exercise_name}</strong> — {entry.reps} × {entry.weight} kg
              <span className="block text-xs text-gray-500">
                {entry.session_title} · {new Date(entry.completed_at).toLocaleString("fr-FR")}
              </span>
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
};
