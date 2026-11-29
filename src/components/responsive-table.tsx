import type { ReactNode } from "react";

interface ResponsiveTableProps {
  children: ReactNode;
  label?: string;
}

export function ResponsiveTable({
  children,
  label = "Data table",
}: ResponsiveTableProps) {
  return (
    <div
      className="w-full min-w-0 max-w-full"
    >
      <p className="mb-2 text-xs text-muted-foreground md:hidden">
        Swipe horizontally to view all columns.
      </p>

      <div
        className="w-full overflow-x-auto rounded-xl border focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary"
        role="region"
        aria-label={label}
        tabIndex={0}
      >
        {children}
      </div>
    </div>
  );
}
