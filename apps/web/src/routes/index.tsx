import { createFileRoute } from "@tanstack/react-router";

import { MuscuApp } from "@/components/MuscuApp";

export const Route = createFileRoute("/")({
  component: MuscuApp,
});
