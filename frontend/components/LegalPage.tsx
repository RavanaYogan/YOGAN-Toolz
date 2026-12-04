import type { ReactNode } from "react";

/** Long-form text page: privacy policy, terms. */
export default function LegalPage({
  title,
  updated,
  children,
}: {
  title: string;
  updated: string;
  children: ReactNode;
}) {
  return (
    <main className="mx-auto w-full max-w-3xl px-6 pb-24 pt-12">
      <article className="glass rise p-8 sm:p-12 [&_a]:underline [&_h2]:mb-3 [&_h2]:mt-10 [&_h2]:text-xl [&_h2]:font-semibold [&_li]:mt-1.5 [&_p]:mt-3 [&_p]:leading-relaxed [&_p]:text-foreground/85 [&_ul]:mt-3 [&_ul]:list-disc [&_ul]:pl-6 [&_ul]:text-foreground/85">
        <h1 className="text-4xl font-bold tracking-tight">{title}</h1>
        <p className="!mt-2 text-sm !text-faint">Last updated {updated}</p>
        {children}
      </article>
    </main>
  );
}
