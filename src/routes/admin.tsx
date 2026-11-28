import { createFileRoute } from "@tanstack/react-router";
import { AppShell, PageTitle } from "@/components/app-shell";

export const Route = createFileRoute("/admin")({
  component: RouteComponent,
});

function RouteComponent() {
  return (
    <AppShell title="Administration">
      <PageTitle
        title="Administration"
        description="This module is under development."
      />
      <section className="rounded-lg border border-border bg-card p-6">
        <p className="text-sm text-muted-foreground">
          This feature will be connected to the application in the next development phase.
        </p>
      </section>
    </AppShell>
  );
}
