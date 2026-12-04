import type { ReactNode } from "react";

export const AUTH_INPUT_CLASS =
  "w-full rounded-2xl bg-white/[0.05] px-4 py-3 text-sm text-foreground shadow-[inset_0_1px_0_rgb(255_255_255/0.12),inset_0_0_0_1px_rgb(255_255_255/0.09)] outline-none transition-all placeholder:text-faint focus:bg-white/[0.08] focus:shadow-[inset_0_0_0_1px_rgb(255_61_110/0.6),0_0_0_4px_rgb(255_61_110/0.12)]";

/** The centred pane every sign-in screen sits in. */
export default function AuthCard({
  title,
  subtitle,
  children,
}: {
  title: string;
  subtitle?: string;
  children: ReactNode;
}) {
  return (
    <main className="mx-auto w-full max-w-md px-6 pb-24 pt-14">
      <div className="glass rise p-8 sm:p-10">
        <h1 className="text-center text-3xl font-bold tracking-tight">{title}</h1>
        {subtitle && <p className="mt-2 text-center text-sm text-muted">{subtitle}</p>}
        <div className="mt-8">{children}</div>
      </div>
    </main>
  );
}
