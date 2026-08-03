"use client";

import { useState, useSyncExternalStore } from "react";

import { Field, TextInput } from "@/components/ui";
import {
  forgetPassword,
  getRememberedPassword,
  rememberPassword,
  subscribe,
} from "@/lib/credentials";

type Props = {
  label: string;
  value: string;
  onChange: (value: string) => void;
  /** Show the "remember for this session" control. */
  offerRemember?: boolean;
};

function useRemembered(): string | null {
  return useSyncExternalStore(
    subscribe,
    getRememberedPassword,
    () => null, // Server render: there is no session memory.
  );
}

export default function PasswordField({
  label,
  value,
  onChange,
  offerRemember = true,
}: Props) {
  const remembered = useRemembered();
  // Ticked on arrival if a password is already held for this session, so the
  // prefilled value the user sees matches what the box claims.
  const [remember, setRemember] = useState(() => getRememberedPassword() !== null);

  function toggleRemember(next: boolean) {
    setRemember(next);
    if (next) rememberPassword(value);
    else forgetPassword();
  }

  return (
    <Field label={label}>
      <TextInput
        ariaLabel={label}
        type="password"
        value={value}
        onChange={(next) => {
          onChange(next);
          if (remember) rememberPassword(next);
        }}
      />

      {offerRemember && (
        <div className="mt-2 flex items-center justify-between gap-3">
          <label className="flex cursor-pointer items-center gap-2 text-xs text-muted">
            <input
              type="checkbox"
              checked={remember}
              onChange={(event) => toggleRemember(event.target.checked)}
              className="accent-[var(--accent)]"
            />
            Remember for this session only
          </label>

          {remembered !== null && (
            <button
              type="button"
              onClick={() => {
                forgetPassword();
                setRemember(false);
                onChange("");
              }}
              className="text-xs text-accent transition-opacity hover:opacity-75"
            >
              Forget now
            </button>
          )}
        </div>
      )}

      {remember && (
        <p className="mt-1.5 text-xs text-faint">
          Kept in this tab&apos;s memory only — never written to disk, and gone
          when you close or reload the tab.
        </p>
      )}
    </Field>
  );
}
