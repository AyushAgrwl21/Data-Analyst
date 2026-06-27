/**
 * 404 page — unknown routes.
 */

import { Link } from "react-router-dom";

import { ROUTES } from "@/routes/paths";

export function NotFoundPage() {
  return (
    <section className="flex min-h-[60vh] flex-col items-center justify-center text-center">
      <h1 className="text-3xl font-semibold text-foreground">404</h1>
      <p className="mt-2 text-sm text-muted-foreground">The page you requested does not exist.</p>
      <Link
        to={ROUTES.upload}
        className="mt-6 rounded-md bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:opacity-90"
      >
        Go to Upload
      </Link>
    </section>
  );
}
