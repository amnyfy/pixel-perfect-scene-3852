import type { ReactNode } from "react";
import type { LucideIcon } from "lucide-react";

interface MetricCardProps {
  label: string;
  value: string | number;
  description?: string;
  icon: LucideIcon;
}

export function MetricCard({
  label,
  value,
  description,
  icon: Icon,
}: MetricCardProps) {
  return (
    <article className="dashboard-metric">
      <div className="dashboard-metric-icon mb-4">
        <Icon className="size-5" aria-hidden="true" />
      </div>

      <p className="text-sm text-muted-foreground">
        {label}
      </p>

      <p className="dashboard-metric-value mt-1">
        {value}
      </p>

      {description && (
        <p className="mt-2 text-xs text-muted-foreground">
          {description}
        </p>
      )}
    </article>
  );
}

interface DashboardPanelProps {
  title: string;
  description?: string;
  action?: ReactNode;
  children: ReactNode;
}

export function DashboardPanel({
  title,
  description,
  action,
  children,
}: DashboardPanelProps) {
  return (
    <section className="dashboard-panel">
      <header className="mb-5 flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0">
          <h2 className="dashboard-panel-heading">
            {title}
          </h2>

          {description && (
            <p className="mt-1 text-xs text-muted-foreground">
              {description}
            </p>
          )}
        </div>

        {action}
      </header>

      {children}
    </section>
  );
}

interface DashboardHeroProps {
  title: string;
  description: string;
  action?: ReactNode;
}

export function DashboardHero({
  title,
  description,
  action,
}: DashboardHeroProps) {
  return (
    <section className="dashboard-hero">
      <p className="dashboard-eyebrow">
        Your career workspace
      </p>

      <h1 className="premium-heading mt-3 max-w-2xl text-2xl sm:text-3xl">
        {title}
      </h1>

      <p className="mt-3 max-w-xl text-sm leading-relaxed text-muted-foreground">
        {description}
      </p>

      {action && (
        <div className="mt-6 flex flex-wrap gap-3">
          {action}
        </div>
      )}
    </section>
  );
}

interface DashboardEmptyStateProps {
  icon: LucideIcon;
  title: string;
  description: string;
  action?: ReactNode;
}

export function DashboardEmptyState({
  icon: Icon,
  title,
  description,
  action,
}: DashboardEmptyStateProps) {
  return (
    <div className="dashboard-empty-state">
      <div className="dashboard-metric-icon">
        <Icon className="size-5" aria-hidden="true" />
      </div>

      <h3 className="font-medium text-foreground">
        {title}
      </h3>

      <p className="max-w-sm text-sm">
        {description}
      </p>

      {action}
    </div>
  );
}
