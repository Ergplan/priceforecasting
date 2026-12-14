"use client";

import { usePathname, useRouter, useSearchParams } from "next/navigation";

interface Option { value: string; label: string }
interface Props { controls: { name: string; label: string; value: string; options: Option[] }[] }

/** One row of filters above the charts; each change is a new URL, so views are linkable. */
export default function Filters({ controls }: Props) {
  const router = useRouter();
  const path = usePathname();
  const current = useSearchParams();
  const set = (name: string, value: string) => {
    const next = new URLSearchParams(current.toString());
    next.set(name, value);
    // A new market, horizon or area has different issues; a new issue or day keeps the selection.
    if (name !== "issue" && name !== "day") next.delete("issue");
    router.push(`${path}?${next.toString()}`);
  };
  return (
    <div className="filters">
      {controls.map((c) => (
        <label key={c.name}>
          {c.label}
          <select value={c.value} onChange={(e) => set(c.name, e.target.value)} disabled={c.options.length <= 1}>
            {c.options.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
          </select>
        </label>
      ))}
    </div>
  );
}
