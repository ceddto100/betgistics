"use client";

interface Props {
  label: string;
  value: number | "";
  onChange: (v: number | "") => void;
  placeholder?: string;
  hint?: string;
  step?: number;
}

// A labeled numeric input with an optional tooltip explaining the advanced
// stat in plain language.
export function NumberField({ label, value, onChange, placeholder, hint, step = 0.01 }: Props) {
  return (
    <label className="block">
      <span className="label flex items-center gap-1">
        {label}
        {hint && (
          <span className="group relative cursor-help text-slate-500">
            ⓘ
            <span className="pointer-events-none absolute bottom-full left-0 z-10 mb-1 hidden w-48 rounded-md bg-ink-700 p-2 text-[11px] font-normal normal-case tracking-normal text-slate-200 shadow-lg group-hover:block">
              {hint}
            </span>
          </span>
        )}
      </span>
      <input
        type="number"
        step={step}
        className="input"
        value={value}
        placeholder={placeholder}
        onChange={(e) => onChange(e.target.value === "" ? "" : Number(e.target.value))}
      />
    </label>
  );
}
