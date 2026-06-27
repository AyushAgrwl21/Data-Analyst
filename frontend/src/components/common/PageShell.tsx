/**
 * Shared page shell for placeholder pages during incremental development.
 */

interface PageShellProps {
  title: string;
  description: string;
}

export function PageShell({ title, description }: PageShellProps) {
  return (
    <section className="rounded-lg border border-border bg-card p-8">
      <h1 className="text-2xl font-semibold text-foreground">{title}</h1>
      <p className="mt-2 text-sm text-muted-foreground">{description}</p>
    </section>
  );
}
