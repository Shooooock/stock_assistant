import { useState } from "react";

type Props = {
  label: string;
  value: string;
  hint: string;
  tone?: "up" | "down" | "neutral";
};

export function Metric({ label, value, hint, tone = "neutral" }: Props) {
  const [open, setOpen] = useState(false);

  return (
    <div className="metric">
      <div className="metricLabel">
        <span>{label}</span>
        <button
          className="hintButton"
          aria-label={`${label}说明`}
          aria-expanded={open}
          onBlur={() => setOpen(false)}
          onClick={() => setOpen((next) => !next)}
          onMouseEnter={() => setOpen(true)}
          onMouseLeave={() => setOpen(false)}
          type="button"
        >
          !
        </button>
        {open && <div className="hintPopover">{hint}</div>}
      </div>
      <strong className={`metricValue ${tone}`}>{value}</strong>
    </div>
  );
}
